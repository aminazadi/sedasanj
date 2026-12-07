"""Correction failure policy: continue_with_source vs stop.

When every correction model fails, ``continue_with_source`` keeps the original
ASR text, flags the revision and stages analysis, so the call still completes.
With ``stop`` the old terminal failure is preserved.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.models import Transcript, TranscriptRevision
from app.services.provider_errors import ProviderError
from worker_llm import correction

TENANT_ID = uuid4()
CALL_ID = uuid4()
REVISION_ID = uuid4()
OUTBOX_ID = uuid4()

EXHAUSTION = ProviderError(
    "correction_provider_failed",
    "همه مدل‌های تصحیح متن ناموفق بودند.",
    retryable=False,
)


def _revision() -> TranscriptRevision:
    revision = TranscriptRevision(
        id=REVISION_ID,
        tenant_id=TENANT_ID,
        call_id=CALL_ID,
        mode="two_stage",
        trigger="auto",
        ai_provider="aiservice",
        text_models=["model-a"],
    )
    revision.metrics = {}
    revision.provider_task_id = None
    revision.started_at = None
    return revision


def _transcript() -> Transcript:
    return Transcript(call_id=CALL_ID, tenant_id=TENANT_ID, full_text="سلام دنیا")


def _runtime(policy: str) -> SimpleNamespace:
    return SimpleNamespace(
        active_ai_provider="ninerouter_direct",
        correction_timeout_seconds=60,
        correction_failure_policy=policy,
        correction_max_uncertain_ratio=0.35,
        correction_prompt="پرامپت تصحیح",
        correction_text_models=["model-restored"],
    )


class _ScalarsResult:
    def __init__(self, rows: list[object]) -> None:
        self._rows = rows

    def scalars(self) -> _ScalarsResult:
        return self

    def all(self) -> list[object]:
        return self._rows

    def __iter__(self) -> Any:
        return iter(self._rows)


class FakeSession:
    def __init__(
        self,
        *,
        revision: TranscriptRevision,
        transcript: Transcript,
        prior_status: str = "queued",
    ) -> None:
        self.revision = revision
        self.transcript = transcript
        self.prior_status = prior_status

    async def get(self, model: object, key: object) -> object | None:
        if model is TranscriptRevision:
            return self.revision
        if model is Transcript:
            return self.transcript
        return None

    async def scalar(self, statement: object) -> object:
        return self.prior_status

    async def execute(self, statement: object) -> _ScalarsResult:
        return _ScalarsResult([])


class DummyClient:
    """Placeholder client: built before the direct loop, never called."""

    def __init__(self, runtime: SimpleNamespace) -> None:
        pass

    async def close(self) -> None:
        pass


def _patch_pipeline(
    monkeypatch: pytest.MonkeyPatch,
    session: FakeSession,
    policy: str,
) -> dict[str, Any]:
    """Fake the session/tenant/outbox plumbing around the correction flows."""
    state: dict[str, Any] = {"marked": [], "staged": [], "dispatched": [], "failed": None}

    @asynccontextmanager
    async def scope(tenant_id: UUID) -> Any:
        yield session

    async def fake_resolve_tenant(call_id: UUID, tenant_hint: UUID | None) -> UUID:
        return TENANT_ID

    async def fake_resolve_provider_settings(
        session: object,
        capability: str | None = None,
        provider_override: str | None = None,
    ) -> SimpleNamespace:
        return _runtime(policy)

    async def fake_mark_job(session: object, **kwargs: Any) -> None:
        state["marked"].append((kwargs["kind"], kwargs["status"]))

    async def fake_stage_analysis(
        *, tenant_id: UUID, call_id: UUID, revision_id: UUID, session: Any = None
    ) -> UUID:
        state["staged"].append(revision_id)
        return OUTBOX_ID

    async def fake_dispatch(outbox_id: UUID, tenant_id: UUID) -> None:
        state["dispatched"].append(outbox_id)

    async def fake_fail(tenant_id: UUID, call_id: UUID, revision_id: UUID, exc: Exception) -> str:
        state["failed"] = exc
        return "failed"

    monkeypatch.setattr(correction, "session_scope", scope)
    monkeypatch.setattr(correction, "resolve_tenant_for_call", fake_resolve_tenant)
    monkeypatch.setattr(correction, "resolve_provider_settings", fake_resolve_provider_settings)
    monkeypatch.setattr(correction, "CorrectionClient", DummyClient)
    monkeypatch.setattr(
        correction, "source_segments", lambda utterances: [{"id": "1", "text": "سلام دنیا"}]
    )
    monkeypatch.setattr(correction.pipeline, "mark_job", fake_mark_job)
    monkeypatch.setattr(correction, "_stage_analysis", fake_stage_analysis)
    monkeypatch.setattr(correction, "_fail", fake_fail)
    monkeypatch.setattr(correction.outbox, "dispatch_one", fake_dispatch)
    return state


def _payload() -> dict[str, Any]:
    return {
        "call_id": str(CALL_ID),
        "correction_run_id": str(REVISION_ID),
        "tenant_id": str(TENANT_ID),
    }


async def test_invalid_correction_route_is_recorded_without_resolving_it_twice(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    revision = _revision()
    revision.ai_provider = "bifrost_direct"
    session = FakeSession(revision=revision, transcript=_transcript())
    fail = correction._fail
    _patch_pipeline(monkeypatch, session, "stop")
    monkeypatch.setattr(correction, "_fail", fail)

    async def resolve(_session: object, *, capability: str | None = None, **_: Any):
        if capability == "correction":
            raise ProviderError(
                "bifrost_configuration", "Invalid gateway settings", retryable=False
            )
        return SimpleNamespace(correction_max_retries=2)

    monkeypatch.setattr(correction, "resolve_provider_settings", resolve)
    failure = AsyncMock(return_value=False)
    monkeypatch.setattr(correction.pipeline, "handle_failure", failure)

    assert await correction.start_transcript_correction({}, _payload()) == "failed_terminal"
    assert revision.status == "failed"
    assert revision.error_code == "bifrost_configuration"
    assert failure.await_args.kwargs["retryable"] is False
    assert failure.await_args.kwargs["max_attempts_override"] == 2


async def test_requeued_correction_can_use_models_added_after_the_handoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    revision = _revision()
    revision.text_models = []
    session = FakeSession(revision=revision, transcript=_transcript())
    _patch_pipeline(monkeypatch, session, "stop")
    complete = AsyncMock(
        side_effect=ProviderError("llm_provider_credit", "No credit", retryable=False)
    )
    client = SimpleNamespace(complete_direct=complete, close=AsyncMock())
    monkeypatch.setattr(correction, "CorrectionClient", lambda _runtime: client)

    await correction.start_transcript_correction({}, _payload())

    assert complete.await_args.kwargs["model"] == "model-restored"


@pytest.mark.asyncio
async def test_keep_source_text_flags_fallback_and_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    activated: dict[str, Any] = {}
    marked: list[tuple[str, str]] = []

    async def fake_activate(
        session: object,
        *,
        transcript: Transcript,
        revision: TranscriptRevision,
        segments: list[dict[str, Any]],
        uncertain_items: list[dict[str, Any]],
        result: dict[str, Any],
    ) -> None:
        activated["segments"] = segments

    async def fake_mark_job(session: object, **kwargs: Any) -> None:
        marked.append((kwargs["kind"], kwargs["status"]))

    monkeypatch.setattr(correction, "activate_revision", fake_activate)
    monkeypatch.setattr(correction.pipeline, "mark_job", fake_mark_job)

    revision = _revision()
    await correction._keep_source_text(
        object(),
        transcript=_transcript(),
        revision=revision,
        segments=[{"id": "1", "text": "سلام دنیا"}],
        runtime=_runtime("continue_with_source"),
        reason="provider down",
    )

    assert revision.metrics["correction_fallback"] == "source_text"
    assert revision.metrics["correction_fallback_reason"] == "provider down"
    assert activated["segments"][0]["uncertain"] is True
    assert marked == [("correction", "succeeded")]


@pytest.mark.asyncio
async def test_direct_exhaustion_continues_with_source_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = FakeSession(revision=_revision(), transcript=_transcript())
    state = _patch_pipeline(monkeypatch, session, "continue_with_source")

    def exhausted(revision: TranscriptRevision) -> str:
        raise EXHAUSTION

    kept: dict[str, Any] = {}

    async def fake_keep(session: object, **kwargs: Any) -> None:
        kept["reason"] = kwargs["reason"]

    monkeypatch.setattr(correction, "current_correction_model", exhausted)
    monkeypatch.setattr(correction, "_keep_source_text", fake_keep)

    result = await correction.start_transcript_correction({}, _payload())

    assert result == "succeeded"
    assert kept["reason"] == "همه مدل‌های تصحیح متن ناموفق بودند."
    assert state["staged"] == [REVISION_ID]
    assert state["dispatched"] == [OUTBOX_ID]
    assert state["failed"] is None


@pytest.mark.asyncio
async def test_direct_exhaustion_with_stop_policy_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = FakeSession(revision=_revision(), transcript=_transcript())
    state = _patch_pipeline(monkeypatch, session, "stop")

    def exhausted(revision: TranscriptRevision) -> str:
        raise EXHAUSTION

    monkeypatch.setattr(correction, "current_correction_model", exhausted)

    result = await correction.start_transcript_correction({}, _payload())

    assert result == "failed"
    assert isinstance(state["failed"], ProviderError)
    assert state["staged"] == []
    assert state["dispatched"] == []


@pytest.mark.asyncio
async def test_direct_model_error_exhausts_list_and_continues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = FakeSession(revision=_revision(), transcript=_transcript())
    state = _patch_pipeline(monkeypatch, session, "continue_with_source")

    class FailingClient:
        def __init__(self, runtime: SimpleNamespace) -> None:
            pass

        async def complete_direct(
            self,
            segments: list[dict[str, Any]],
            prompt: str,
            *,
            model: str,
        ) -> dict[str, Any]:
            raise ProviderError("llm_provider_response", "model exploded", retryable=False)

        async def close(self) -> None:
            pass

    def exhausted_advance(revision: TranscriptRevision, *, error: str | None = None) -> str:
        raise EXHAUSTION

    kept: dict[str, Any] = {}

    async def fake_keep(session: object, **kwargs: Any) -> None:
        kept["reason"] = kwargs["reason"]

    monkeypatch.setattr(correction, "current_correction_model", lambda revision: "model-a")
    monkeypatch.setattr(correction, "advance_correction_model", exhausted_advance)
    monkeypatch.setattr(correction, "CorrectionClient", FailingClient)
    monkeypatch.setattr(correction, "_keep_source_text", fake_keep)

    result = await correction.start_transcript_correction({}, _payload())

    assert result == "succeeded"
    assert "همه مدل‌های تصحیح ناموفق بودند" in kept["reason"]
    assert state["staged"] == [REVISION_ID]
    assert state["dispatched"] == [OUTBOX_ID]


@pytest.mark.asyncio
async def test_poll_provider_failure_continues_with_source_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    revision = _revision()
    revision.provider_task_id = "task-1"
    session = FakeSession(revision=revision, transcript=_transcript())
    state = _patch_pipeline(monkeypatch, session, "continue_with_source")

    class FailedClient:
        def __init__(self, runtime: SimpleNamespace) -> None:
            pass

        async def status(self, task_id: str) -> dict[str, Any]:
            return {"status": "failed", "error": "provider boom"}

        async def close(self) -> None:
            pass

    def exhausted_advance(revision: TranscriptRevision, *, error: str | None = None) -> str:
        raise EXHAUSTION

    kept: dict[str, Any] = {}

    async def fake_keep(session: object, **kwargs: Any) -> None:
        kept["reason"] = kwargs["reason"]

    monkeypatch.setattr(correction, "advance_correction_model", exhausted_advance)
    monkeypatch.setattr(correction, "CorrectionClient", FailedClient)
    monkeypatch.setattr(correction, "_keep_source_text", fake_keep)

    result = await correction.poll_transcript_correction({}, _payload())

    assert result == "succeeded"
    assert kept["reason"] == "provider boom"
    assert state["staged"] == [REVISION_ID]
    assert state["dispatched"] == [OUTBOX_ID]


@pytest.mark.asyncio
async def test_poll_provider_failure_with_stop_policy_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    revision = _revision()
    revision.provider_task_id = "task-1"
    session = FakeSession(revision=revision, transcript=_transcript())
    state = _patch_pipeline(monkeypatch, session, "stop")

    class FailedClient:
        def __init__(self, runtime: SimpleNamespace) -> None:
            pass

        async def status(self, task_id: str) -> dict[str, Any]:
            return {"status": "failed", "error": "provider boom"}

        async def close(self) -> None:
            pass

    def exhausted_advance(revision: TranscriptRevision, *, error: str | None = None) -> str:
        raise EXHAUSTION

    monkeypatch.setattr(correction, "advance_correction_model", exhausted_advance)
    monkeypatch.setattr(correction, "CorrectionClient", FailedClient)

    result = await correction.poll_transcript_correction({}, _payload())

    assert result == "failed"
    assert isinstance(state["failed"], ProviderError)
    assert state["staged"] == []
