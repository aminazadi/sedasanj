from contextlib import asynccontextmanager
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.config import Settings
from app.errors import ERROR_STATUS, ApiError
from app.services import call_retranscription, transcript_corrections
from app.services.audio import AudioPreprocessingConfig
from app.services.call_speakers import render_turns
from app.services.provider_errors import ASR_NO_SPEECH_DETAIL, ProviderError, classify_failure
from worker_asr import main
from worker_asr.engine import AsrSegment, VoiceSanjEngine

SHENAVA_CALL_MODEL = "shenava-koochik-v1-5-rnnt"


async def test_call_mode_overrides_provider_and_disables_preprocessing(monkeypatch) -> None:
    from app.services import platform

    monkeypatch.setattr(
        platform, "get_settings", lambda: Settings(audio_preprocessing_enabled=True)
    )
    monkeypatch.setattr(main, "build_engine", lambda settings: settings)
    tenant = SimpleNamespace(call_asr_mode="vad_segment", call_asr_profile="telephony")
    stored = [
        SimpleNamespace(key="asr_ai_provider", value="ninerouter_direct"),
        SimpleNamespace(key="ninerouter_asr_model", value="openai/whisper-1"),
    ]
    session = SimpleNamespace(
        get=AsyncMock(return_value=tenant),
        execute=AsyncMock(return_value=SimpleNamespace(scalars=lambda: stored)),
    )
    _, preprocessing, runtime = await main._engine_for_job(
        {}, session, "ninerouter_direct", "snapshot", uuid4()
    )
    assert runtime.call_asr_mode == "vad_segment"
    assert runtime.call_asr_profile == "telephony"
    # A direct gateway route is honoured for VAD-segmented calls too.  The old silent
    # downgrade to AISERVICE made the panel claim 9Router while every call stayed local.
    assert runtime.active_ai_provider == "ninerouter_direct"
    assert runtime.asr_engine == "whisper"
    assert runtime.asr_model_name == "openai/whisper-1"
    assert preprocessing.enabled is False


async def test_voice_engine_keeps_primary_on_both_channels_and_tracks_fallback(wav_file) -> None:
    settings = Settings(
        voicesanj_api_key="fixture",
        call_asr_mode="vad_segment",
        call_asr_profile="telephony",
        call_asr_telephony_threshold=0.41,
        call_asr_fallback_models=["fallback"],
        voicesanj_asr_model=SHENAVA_CALL_MODEL,
        correction_audio_models=["unrelated-correction-model"],
        mono_diarization_enabled=True,
    )
    engine = VoiceSanjEngine(settings)
    engine._client.transcribe = AsyncMock(
        side_effect=[
            {"model": "fallback", "text": "سلام"},
            {
                "model": SHENAVA_CALL_MODEL,
                "segments": [
                    {
                        "start": 0.1,
                        "end": 0.6,
                        "text": "بفرمایید",
                        "timestamp_source": "silero_vad",
                    },
                ],
            },
        ]
    )
    left = await engine.transcribe(wav_file(), diarize=True)
    right = await engine.transcribe(wav_file())
    for request in engine._client.transcribe.await_args_list:
        assert request.kwargs["model"] == SHENAVA_CALL_MODEL
        assert request.kwargs["models"] == [SHENAVA_CALL_MODEL, "fallback"]
        assert request.kwargs["segmenter"] == "silero_vad"
        assert request.kwargs["engine_profile"] == "telephony"
        assert request.kwargs["silero_threshold"] == 0.41
        assert request.kwargs["diarize"] is False

    model, identity = main.call_asr_identity(
        [(0, left[0]), (1, right[0])], engine, settings, AudioPreprocessingConfig(enabled=False)
    )
    assert model == f"fallback+{SHENAVA_CALL_MODEL}"
    assert identity == (
        "ch0:fallback|preprocess:none|segmenter:legacy;"
        f"ch1:{SHENAVA_CALL_MODEL}|preprocess:none|segmenter:silero-vad"
        "|profile:telephony|threshold:0.41"
    )


async def test_tinyasr_models_never_get_fallback_models() -> None:
    # TinyASR failures must stay visible for every TinyASR model, not only tinyasr-en-fa-v1.
    for model in ("tinyasr-en-fa-v1", "shenava-rizeh-v1-5-tinyasr"):
        engine = VoiceSanjEngine(
            Settings(
                voicesanj_api_key="fixture",
                call_asr_mode="vad_segment",
                call_asr_model=model,
                call_asr_fallback_models=["fallback"],
            )
        )
        assert engine._models == [model]


async def test_silero_mode_runs_the_admin_model_alone(wav_file) -> None:
    # The general ASR model alone: no implicit Shenava primary and no implicit fallback.
    general = VoiceSanjEngine(
        Settings(
            voicesanj_api_key="fixture",
            call_asr_mode="vad_segment",
            voicesanj_asr_model="whisper-persian-v4",
        )
    )
    assert general.model_name == "whisper-persian-v4"
    assert general._models == ["whisper-persian-v4"]
    general._client.transcribe = AsyncMock(
        return_value={"model": "whisper-persian-v4", "text": "سلام"}
    )
    await general.transcribe(wav_file())
    request = general._client.transcribe.await_args.kwargs
    assert (request["model"], request["models"], request["segmenter"]) == (
        "whisper-persian-v4",
        None,
        "silero_vad",
    )

    # An explicit call model wins; only the explicit fallback list adds models.
    explicit = VoiceSanjEngine(
        Settings(
            voicesanj_api_key="fixture",
            call_asr_mode="vad_segment",
            call_asr_model=" whisper-large-v3 ",
            call_asr_fallback_models=["buzzasr-persian"],
            voicesanj_asr_model="whisper-persian-v4",
        )
    )
    assert explicit._models == ["whisper-large-v3", "buzzasr-persian"]

    # The legacy path ignores the call model.
    legacy = VoiceSanjEngine(
        Settings(
            voicesanj_api_key="fixture",
            call_asr_mode="legacy",
            call_asr_model="whisper-large-v3",
            voicesanj_asr_model="buzzasr-persian",
        )
    )
    assert legacy.model_name == "buzzasr-persian"


async def test_platform_call_model_reaches_runtime_settings(monkeypatch) -> None:
    from app.services import platform

    monkeypatch.setattr(platform, "get_settings", lambda: Settings())
    stored = [SimpleNamespace(key="call_asr_model", value=" whisper-large-v3 ")]
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalars=lambda: stored)),
    )
    runtime = await platform.resolve_provider_settings(session, capability="asr")
    assert runtime.call_asr_model == "whisper-large-v3"
    assert (await platform.effective_models(session))["call_asr_model"] == " whisper-large-v3 "
    # No stored row: the Shenava default applies (empty means "use the default").
    session.execute.return_value = SimpleNamespace(scalars=lambda: [])
    assert (
        await platform.resolve_provider_settings(session, capability="asr")
    ).call_asr_model == ""


async def test_one_silent_channel_does_not_drop_speech_or_mask_other_errors(
    monkeypatch,
    tmp_path,
) -> None:
    engine = SimpleNamespace(
        transcribe=AsyncMock(
            side_effect=[
                ProviderError("asr_no_speech", ASR_NO_SPEECH_DETAIL, retryable=False),
                [AsrSegment(200, 800, "سلام")],
            ]
        )
    )
    monkeypatch.setattr(main, "split_channels", AsyncMock())
    rows = await main._transcribe_tracks(engine, tmp_path / "call.wav", tmp_path, 2)
    assert [(channel, row.text) for channel, row in rows] == [(1, "سلام")]
    engine.transcribe.side_effect = [[], []]
    with pytest.raises(ProviderError) as error:
        await main._transcribe_tracks(engine, tmp_path / "call.wav", tmp_path, 2)
    assert classify_failure(error.value, kind="asr") == (
        "asr_no_speech",
        ASR_NO_SPEECH_DETAIL,
        False,
    )
    engine.transcribe.side_effect = [
        ProviderError("asr_no_speech", ASR_NO_SPEECH_DETAIL, retryable=False),
        RuntimeError("ASR model missing"),
    ]
    with pytest.raises(RuntimeError, match="model missing"):
        await main._transcribe_tracks(engine, tmp_path / "call.wav", tmp_path, 2)


async def test_corrected_text_keeps_outbound_labels_and_timestamps() -> None:
    tenant_id, call_id, revision_id = uuid4(), uuid4(), uuid4()
    session = SimpleNamespace(
        add=lambda row: None,
        get=AsyncMock(
            side_effect=[
                SimpleNamespace(direction="outbound"),
                SimpleNamespace(speaker_mode="dual_channel"),
            ]
        ),
    )
    transcript = SimpleNamespace(call_id=call_id, active_asr_revision_id=uuid4())
    revision = SimpleNamespace(id=revision_id, tenant_id=tenant_id, metrics=None)
    segments = [
        {
            "id": str(uuid4()),
            "channel": 0,
            "t_start_ms": 1000,
            "t_end_ms": 2000,
            "text": "سلام",
            "corrected_text": "سلام.",
            "uncertain": False,
        },
        {
            "id": str(uuid4()),
            "channel": 1,
            "t_start_ms": 3000,
            "t_end_ms": 5000,
            "text": "بفرمایید",
            "corrected_text": "بفرمایید.",
            "uncertain": False,
        },
    ]
    await transcript_corrections.activate_revision(
        session,
        transcript=transcript,
        revision=revision,
        segments=segments,
        uncertain_items=[],
        result={},
    )
    assert transcript.corrected_text == "[agent 00:01] سلام.\n[caller 00:03] بفرمایید."
    assert render_turns([(0, 0, "سلام")], "outbound", "mono_unknown") == "[speaker_1 00:00] سلام"


async def test_batch_stage_reuses_campaign_and_blocks_busy_call() -> None:
    found = SimpleNamespace(scalar_one_or_none=lambda: object())
    absent = SimpleNamespace(scalar_one_or_none=lambda: None)
    call = SimpleNamespace(id=uuid4(), tenant_id=uuid4(), audio_id=uuid4(), status="complete")
    session = SimpleNamespace(get=AsyncMock(return_value=SimpleNamespace(tenant_id=call.tenant_id)))
    session.execute = AsyncMock(side_effect=[found, absent])
    session.scalar = AsyncMock(side_effect=[None, uuid4()])
    assert await call_retranscription.stage(session, call, campaign="pilot-1") is None
    session.execute.side_effect = [found, found]
    with pytest.raises(ApiError) as error:
        await call_retranscription.stage(session, call)
    assert error.value.code == "call_retranscription_busy"


async def test_retranscription_reuses_unbilled_analysis_after_correction(monkeypatch) -> None:
    from worker_llm import correction

    run = SimpleNamespace(id=uuid4(), ai_provider="aiservice", result=None)
    call = SimpleNamespace(status="correcting")
    tenant_id = uuid4()
    revision_id = uuid4()
    revision = SimpleNamespace(
        id=revision_id,
        tenant_id=tenant_id,
        trigger="automatic",
        metrics={"previous_status": "failed_terminal"},
    )

    async def get(model, _key):
        return revision if model is correction.TranscriptRevision else call

    session = SimpleNamespace(
        get=get,
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: run)),
        scalar=AsyncMock(return_value=None),
        add=lambda row: None,
        flush=AsyncMock(),
    )

    @asynccontextmanager
    async def scope(_tenant):
        yield session

    stage = AsyncMock(return_value=uuid4())
    monkeypatch.setattr(correction, "session_scope", scope)
    monkeypatch.setattr(correction.analysis_runs, "ensure_snapshot", AsyncMock())
    monkeypatch.setattr(correction.processing_events, "record", AsyncMock())
    monkeypatch.setattr(correction.outbox, "stage_job", stage)
    monkeypatch.setattr(correction.pipeline, "supersede_older_queued_jobs", AsyncMock())
    await correction._stage_analysis(tenant_id=tenant_id, call_id=uuid4(), revision_id=revision_id)
    assert stage.await_args.kwargs["reanalysis"] is True
    assert stage.await_args.kwargs["previous_status"] == "failed_terminal"
    assert run.result == {"_reanalysis": True, "_previous_status": "failed_terminal"}


async def test_correction_handoff_does_not_stage_a_second_analysis(monkeypatch) -> None:
    """A repeated recovery delivery must not reset the call or queue another analysis."""
    from worker_llm import correction

    tenant_id = uuid4()
    revision_id = uuid4()
    revision = SimpleNamespace(id=revision_id, tenant_id=tenant_id, trigger="manual", metrics={})
    call = SimpleNamespace(status="analyzing")
    session = SimpleNamespace(
        get=AsyncMock(side_effect=[revision, call]),
        scalar=AsyncMock(return_value=uuid4()),
        add=lambda row: None,
        flush=AsyncMock(),
    )

    @asynccontextmanager
    async def scope(_tenant):
        yield session

    stage = AsyncMock(return_value=uuid4())
    monkeypatch.setattr(correction, "session_scope", scope)
    monkeypatch.setattr(correction.outbox, "stage_job", stage)
    monkeypatch.setattr(correction.processing_events, "record", AsyncMock())

    assert (
        await correction._stage_analysis(
            tenant_id=tenant_id, call_id=uuid4(), revision_id=revision_id
        )
        is None
    )
    stage.assert_not_awaited()
    assert call.status == "analyzing"


async def test_retranscription_reuses_unbilled_analysis_after_emotion(monkeypatch) -> None:
    from worker_emotion import main as emotion

    call = SimpleNamespace(status="emotion_analyzing")
    run = SimpleNamespace(result={"_reanalysis": True, "_previous_status": "complete"})
    session = SimpleNamespace(
        get=AsyncMock(side_effect=[call, run]),
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: None)),
        add=lambda row: None,
        flush=AsyncMock(),
    )

    @asynccontextmanager
    async def scope(_tenant):
        yield session

    stage = AsyncMock(return_value=uuid4())
    monkeypatch.setattr(emotion, "session_scope", scope)
    settings = AsyncMock(return_value=Settings(correction_enabled=False))
    monkeypatch.setattr(emotion, "resolve_provider_settings", settings)
    monkeypatch.setattr(emotion.processing_events, "record", AsyncMock())
    monkeypatch.setattr(emotion.outbox, "stage_job", stage)
    await emotion._stage_llm(
        tenant_id=uuid4(),
        call_id=uuid4(),
        analysis_run_id=uuid4(),
        message="",
    )
    assert stage.await_args.kwargs["reanalysis"] is True
    assert stage.await_args.kwargs["previous_status"] == "complete"
    settings.assert_awaited_once_with(session)


async def test_manual_correction_resolves_its_own_capability(monkeypatch) -> None:
    """The revision snapshots the correction provider, not the global one.

    Resolving without ``capability="correction"`` ignored a per-capability direct gateway:
    the worker then read the wrong provider from the revision it had just created.
    """
    from app.deps import Principal
    from app.routers import calls

    call = SimpleNamespace(id=uuid4(), tenant_id=uuid4(), status="transcribed")
    transcript = SimpleNamespace(call_id=call.id)
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: transcript))
    )

    @asynccontextmanager
    async def scope(_tenant):
        yield session

    async def load_call(*_args, **_kwargs):
        return call

    seen: list[str | None] = []

    async def resolve(_session, *, capability=None, **_kwargs):
        seen.append(capability)
        return Settings(correction_enabled=True)

    revision = SimpleNamespace(id=uuid4(), status="queued")

    async def create(*_args, **kwargs):
        assert kwargs["runtime"].active_ai_provider == "aiservice"
        return revision, SimpleNamespace(), uuid4(), True

    monkeypatch.setattr(calls, "_load_call", load_call)
    monkeypatch.setattr(calls, "session_scope", scope)
    monkeypatch.setattr(calls, "resolve_provider_settings", resolve)
    monkeypatch.setattr(calls, "create_revision", create)
    monkeypatch.setattr(calls.call_retranscription, "ensure_no_active", AsyncMock())
    monkeypatch.setattr(calls.token_quota, "require_ai_work", AsyncMock())
    monkeypatch.setattr(calls.audit, "record", AsyncMock())
    monkeypatch.setattr(calls.outbox, "dispatch_one", AsyncMock())
    monkeypatch.setattr(calls, "client_ip", lambda request: None)
    principal = Principal(kind="user", id=uuid4(), tenant_id=call.tenant_id, role="operator")

    await calls.correct_call_transcript(call.id, None, principal)  # type: ignore[arg-type]

    assert seen == ["correction"]


async def test_emotion_handoff_resolves_the_correction_capability(monkeypatch) -> None:
    from worker_emotion import main as emotion

    call = SimpleNamespace(status="emotion_analyzing")
    seen: list[tuple[str | None, bool]] = []

    async def resolve(_session, *, capability=None, defer_correction_validation=False):
        seen.append((capability, defer_correction_validation))
        return Settings(correction_enabled=True)

    session = SimpleNamespace(
        get=AsyncMock(side_effect=[call, SimpleNamespace(result={}), object()]),
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: None)),
        add=lambda row: None,
        flush=AsyncMock(),
    )

    @asynccontextmanager
    async def scope(_tenant):
        yield session

    monkeypatch.setattr(emotion, "session_scope", scope)
    monkeypatch.setattr(emotion, "resolve_provider_settings", resolve)
    correction_outbox = uuid4()
    create_revision = AsyncMock(return_value=(None, None, correction_outbox, True))
    monkeypatch.setattr(emotion, "create_revision", create_revision)

    result = await emotion._stage_llm(
        tenant_id=uuid4(), call_id=uuid4(), analysis_run_id=uuid4(), message=""
    )

    assert result == correction_outbox
    assert seen == [(None, False), ("correction", True)]
    create_revision.assert_awaited_once()


def test_asr_rollout_help_covers_all_new_errors(monkeypatch) -> None:
    path = (
        Path(__file__).resolve().parents[1] / "apps/api/alembic/versions/0100_call_asr_rollout.py"
    )
    spec = spec_from_file_location("call_asr_migration", path)
    assert spec is not None and spec.loader is not None
    migration = module_from_spec(spec)
    spec.loader.exec_module(migration)
    codes = {
        code
        for _, _, code, action, paragraphs in migration.ARTICLES
        if code and action and paragraphs
    }
    assert codes == {"asr_no_speech", "call_asr_settings_invalid", "call_retranscription_busy"}
    assert codes <= ERROR_STATUS.keys()
    assert Settings.model_fields["max_upload_bytes"].default == 512 * 1024 * 1024

    ddl = []
    dml = []
    monkeypatch.setattr(migration.op, "execute", ddl.append)
    monkeypatch.setattr(
        migration.op,
        "get_bind",
        lambda: SimpleNamespace(execute=lambda sql, params: dml.append((str(sql), params))),
    )
    migration.upgrade()
    assert len(ddl) == 3
    assert all(";" not in sql for sql in [*ddl, *(sql for sql, _ in dml)])
    assert {params["code"] for _, params in dml if "code" in params} == codes
    migration.downgrade()
    assert ddl[-3:] == [
        "ALTER TABLE asr_transcript_revisions DROP COLUMN asr_identity",
        "ALTER TABLE tenants DROP COLUMN call_asr_profile",
        "ALTER TABLE tenants DROP COLUMN call_asr_mode",
    ]
