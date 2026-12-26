from functools import lru_cache
from typing import Literal, Self
from uuid import UUID

from cryptography.fernet import Fernet
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULTS = frozenset({"change-me-change-me-change-me-32"})

# Every capability is executed either by the platform's own AISERVICE or by one of the
# OpenAI-compatible gateways connected to it. The value names the execution path only; the
# gateway connection and the model are chosen per capability.
AI_PROVIDER = Literal[
    "aiservice", "ninerouter_direct", "bifrost_direct", "openai_direct", "deepseek_direct"
]


def normalize_api_key(value: str | None) -> str:
    """Strip whitespace, wrapping quotes, and an accidental Bearer prefix."""
    if value is None:
        return ""
    secret = value.strip()
    if secret.lower().startswith("bearer "):
        secret = secret[7:].strip()
    if len(secret) >= 2 and secret[0] == secret[-1] and secret[0] in {'"', "'"}:
        secret = secret[1:-1].strip()
    return secret


class Settings(BaseSettings):
    """Runtime configuration, §7.4. Everything is env driven; nothing secret has a default."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://cbi:cbi@127.0.0.1:5432/cbi"
    provisioner_database_url: str | None = None
    tenant_database_master_key: str | None = None
    platform_secrets_key: str | None = None
    voice_enabled: bool = False
    voice_turn_secret: SecretStr | None = None
    # Private/LAN TURN address advertised as a fallback for clients that can reach it.
    voice_turn_internal_host: str = ""
    voice_gateway_secret: SecretStr | None = None
    voice_wg_public_key: str = ""
    # Base64 32-byte Ed25519 seed used to sign FreePBX module releases.
    module_release_signing_key: str | None = None
    module_release_signing_key_file: str | None = None
    tenant_databases_enabled: bool = False
    tenant_database_auto_migrate: bool = False
    tenant_database_upgrade_pilot: tuple[UUID, ...] = ()
    control_database_pool_size: int = Field(default=10, ge=2, le=50)
    control_database_pool_overflow: int = Field(default=10, ge=0, le=50)
    tenant_database_pool_size: int = Field(default=3, ge=1, le=20)
    # Size of each tenant's own engine pool; it doubles as the per-tenant
    # concurrency cap so one busy tenant cannot starve the rest of the fleet.
    tenant_database_engine_pool_size: int = Field(default=2, ge=1, le=20)
    # A starved tenant pool used to hang the request forever (max_overflow=0 and no
    # timeout). Ten seconds turns it into a retryable 503 that the module can back off on.
    tenant_database_pool_timeout_seconds: float = Field(default=10.0, ge=1, le=120)
    tenant_database_max_pools: int = Field(default=20, ge=1, le=256)
    tenant_database_pool_idle_seconds: int = Field(default=900, ge=60, le=86400)
    tenant_migration_batch_size: int = Field(default=500, ge=10, le=5000)
    tenant_migration_max_attempts: int = Field(default=5, ge=1, le=20)
    tenant_migration_drain_seconds: int = Field(default=1800, ge=30, le=7200)
    tenant_migration_rollback_days: int = Field(default=7, ge=1, le=90)
    org_archive_max_bytes: int = Field(default=10 * 1024**3, ge=1024, le=30 * 1024**3)
    org_archive_expanded_max_bytes: int = Field(default=20 * 1024**3, ge=1024)
    org_archive_write_v2: bool = False
    org_archive_v2_tenants: tuple[UUID, ...] = ()
    org_backup_allow_plain_ftp: bool = False
    platform_backup_allow_plain_ftp: bool = False
    platform_backup_private_networks: tuple[str, ...] = ()
    platform_backup_spool: str = "/spool"
    tenant_backup_enabled: bool = True
    tenant_backup_write_v2: bool = False
    tenant_backup_max_bytes: int = Field(default=32 * 1024**3, ge=1024, le=32 * 1024**3)
    tenant_backup_interval_hours: int = Field(default=24, ge=1, le=168)
    tenant_backup_retention_days: int = Field(default=30, ge=1, le=3650)
    storage_pilot_enabled: bool = False
    storage_automatic_delete_enabled: bool = False
    redis_url: str = "redis://127.0.0.1:6379/0"
    assistant_export_ttl_minutes: int = Field(default=60, ge=1, le=1440)
    assistant_event_retention_days: int = Field(default=7, ge=1, le=90)
    assistant_dedicated_queue: bool = False
    assistant_dedicated_tenants: tuple[UUID, ...] = ()

    environment: Literal["development", "production"] = "development"
    # Debug conveniences (OTP returned in the response / written to the log) need BOTH
    # ENVIRONMENT=development and this explicit flag, so a deployment that merely forgot
    # ENVIRONMENT=production still never leaks verification codes. scripts/dev.sh sets it.
    allow_insecure_dev: bool = False

    minio_endpoint: str = "http://127.0.0.1:9000"
    minio_public_endpoint: str | None = None
    minio_access_key: str = "cbi"
    minio_secret_key: str = "cbi-secret"
    minio_bucket_audio: str = "audio"
    minio_region: str = "us-east-1"

    jwt_secret: str = "change-me-change-me-change-me-32"
    access_token_ttl_minutes: int = 480
    refresh_token_ttl_days: int = 14
    api_key_pepper: str = "change-me-change-me-change-me-32"

    shenava_model_path: str = "/models/shenava-koochik-int8.bin"
    asr_engine: Literal["shenava", "whisper", "voicesanj", "fixture", "tinyasr"] = "shenava"
    asr_model_name: str = "shenava-koochik"
    asr_model_version: str = "int8-v1"
    whisper_model: str = "whisper-1"
    whisper_base_url: str | None = None
    asr_language: str = "fa"
    # Runtime carriers populated from admin-managed platform settings.
    asr_provider_base_url: str | None = None
    asr_provider_api_key: str | None = None
    aiservice_asr_path: str = "/v1/audio/transcriptions"
    aiservice_diarization_path: str = "/v1/audio/diarize"
    aiservice_analysis_path: str = "/v1/chat/tasks"
    aiservice_chat_path: str = "/v1/chat/tasks"
    aiservice_decision_path: str = "/v1/decisions"
    aiservice_embedding_path: str = "/v1/embeddings"

    # Optional, admin-managed audio preparation performed before ASR.  The
    # remote provider receives the resulting PCM WAV through its documented
    # transcription contract; no undocumented denoiser fields are sent.
    audio_preprocessing_enabled: bool = False
    audio_denoiser_model: Literal["none", "speech-afftdn-balanced", "speech-afftdn-strong"] = (
        "speech-afftdn-balanced"
    )
    audio_enhancement_model: Literal[
        "none", "speech-clarity-balanced", "speech-clarity-strong", "speech-telephony-adaptive"
    ] = "speech-clarity-balanced"
    # Used only by the adaptive telephony model: every channel is lifted to this integrated
    # loudness, never by more than audio_max_gain_db.
    audio_target_loudness_lufs: float = Field(default=-20.0, ge=-30.0, le=-12.0)
    audio_max_gain_db: float = Field(default=30.0, ge=0.0, le=40.0)
    mono_diarization_enabled: bool = False
    diarization_model: str = "sherpa-diarization-2speaker"
    # Runtime carrier only — set from admin Settings via resolve_provider_settings. The admin
    # chooses where speaker diarization runs; ``diarization_proxy`` sends the audio to that
    # provider instead of always calling the local aiservice queue.
    diarization_provider: AI_PROVIDER = "aiservice"
    turn_min_seconds: float = Field(default=0.3, ge=0.1, le=3.0)
    turn_padding_seconds: float = Field(default=0.2, ge=0.0, le=1.0)
    turn_merge_gap_ms: int = Field(default=1200, ge=0, le=5000)

    # Rubika's wire facts (text cap, webhook secret mechanism, the `requestSendFile` multipart field
    # and size cap) are undocumented and unverified. It ships off: `registry.build_bot` refuses it,
    # so no tenant can register a token, no webhook answers, and every delivery naming it reports
    # `messenger_platform_unsupported` instead of failing in a way nobody can diagnose.
    messenger_rubika_enabled: bool = False

    voice_sentiment_enabled: bool = False
    voice_sentiment_model: str = "iic/emotion2vec_plus_base"
    voice_sentiment_model_revision: str = "b318240bfe67db81a8c572ecb37ce9c3759b81c9"
    voice_sentiment_hub: Literal["hf", "huggingface", "ms", "modelscope"] = "hf"
    voice_sentiment_device: Literal["cpu"] = "cpu"
    voice_sentiment_cpu_threads: int = Field(default=2, ge=1, le=32)
    voice_sentiment_window_seconds: float = Field(default=8.0, ge=2.0, le=30.0)
    voice_sentiment_min_seconds: float = Field(default=1.0, ge=0.25, le=5.0)
    voice_sentiment_max_windows: int = Field(default=720, ge=10, le=5000)
    voice_sentiment_timeout_seconds: float = Field(default=900.0, ge=30.0, le=3600.0)
    max_concurrent_emotion_jobs: int = Field(default=1, ge=1, le=8)

    # Opt-in shadow only; never replaces the active call pipeline.
    asr_stream_lab_url: str | None = None
    asr_stream_lab_api_key: SecretStr | None = None
    asr_stream_lab_tenant_id: UUID | None = None
    asr_stream_lab_auto_model: str = Field(default="", max_length=128)

    voicesanj_base_url: str = "https://aiservice.voicesanj.ir"
    # Runtime carrier only — set from admin Settings via resolve_provider_settings.
    voicesanj_api_key: str | None = None
    voicesanj_asr_model: str = "buzzasr-persian"
    call_asr_mode: Literal["legacy", "vad_segment"] = "legacy"
    call_asr_profile: Literal["jalase_negar", "telephony"] = "jalase_negar"
    call_asr_telephony_threshold: float | None = Field(default=None, gt=0, lt=1)
    call_asr_fallback_models: list[str] = Field(default_factory=list)
    # Model used by the Silero-VAD call path; empty means the general ASR model.
    call_asr_model: str = ""
    voicesanj_llm_model: str = "dorna-8b-q4_k_m"
    voicesanj_text_correction_style: Literal["formal", "semi_formal", "action"] = "formal"
    voicesanj_correction_timeout_seconds: float = 120.0
    voicesanj_poll_interval_seconds: float = 2.0
    voicesanj_poll_timeout_seconds: float = 1800.0
    # Time a task may sit queued at aiservice before the client gives up (processing is bounded
    # separately by voicesanj_poll_timeout_seconds).
    voicesanj_queue_wait_timeout_seconds: float = 21600.0
    # Continuous provider unreachability tolerated while polling one task.
    voicesanj_poll_outage_tolerance_seconds: float = 300.0
    # Read timeout for the synchronous /v1/chat/completions route; aiservice itself waits 120 s.
    voicesanj_sync_read_timeout_seconds: float = Field(default=120.0, ge=30.0, le=600.0)
    correction_enabled: bool = True
    correction_mode: Literal["text_only", "audio_only", "two_stage"] = "two_stage"
    correction_audio_models: list[str] = Field(default_factory=lambda: ["buzzasr-persian"])
    correction_text_models: list[str] = Field(default_factory=lambda: ["dorna-8b-q4_k_m"])
    correction_prompt: str = (
        "رونویسی فارسی را فقط با حفظ کامل معنا، ترتیب قطعه‌ها، نام‌ها، اعداد و زمان‌ها "
        "اصلاح کن. برای هر بخش نامطمئن یک مورد در uncertain_items ثبت کن."
    )
    correction_strictness: Literal["strict", "balanced"] = "strict"
    correction_max_uncertain_ratio: float = Field(default=0.25, ge=0.0, le=1.0)
    correction_timeout_seconds: int = Field(default=1800, ge=60, le=3600)
    correction_max_retries: int = Field(default=3, ge=1, le=5)
    # When every correction model fails, `continue_with_source` keeps the raw ASR text
    # (all segments flagged uncertain) and lets analysis proceed instead of killing the call.
    correction_failure_policy: Literal["stop", "continue_with_source"] = "continue_with_source"
    decision_api_key: str | None = None
    decision_model: str = "gliner2_5_multi_decide"
    decision_fallback_model: str = "laya_multilingual"
    decision_confidence_threshold: float = 0.72
    embedding_base_url: str | None = None
    embedding_api_key: str | None = None
    embedding_model: str = ""

    llama_server_urls: str = "http://llm1:8081,http://llm2:8081"
    llm_model: str = "dorna-llama3-8b-instruct-q4_k_m"
    llm_client: Literal["llama", "voicesanj", "ninerouter", "fixture"] = "llama"
    prompt_version: str = "extract-fa-v3"
    llm_timeout_seconds: float = 300.0
    # Supported by VoiceSanj's documented ChatCompletionRequest (1..4096).
    llm_max_tokens: int = Field(default=1200, ge=256, le=8192)
    # Must stay below worker-llm's ARQ timeout so timeout failures pass through
    # the normal retry/failure bookkeeping instead of leaving a running row.
    analysis_timeout_seconds: float = Field(default=1500.0, ge=60.0, le=1700.0)
    max_concurrent_asr_jobs: int = Field(default=10, ge=1, le=256)
    # Jobs one worker-asr process runs at once; total = replicas x this. Keep it at or below what
    # aiservice can queue (see its ASR_QUEUE_LIMIT) so a surge is not rejected with 503.
    asr_worker_max_jobs: int = Field(default=4, ge=1, le=64)
    max_concurrent_llm_submissions: int = Field(default=16, ge=1, le=256)
    analysis_concurrency: int = Field(default=1, ge=1, le=3)
    analysis_continuation_queue_enabled: bool = False
    # Last-resort watchdog: a non-terminal call with no update for this long is
    # stopped and its hold released, so no call can sit in a processing state forever.
    call_stuck_timeout_hours: int = Field(default=72, ge=1, le=720)
    # A call that ended in `failed_terminal` is re-driven automatically (analysis from
    # its existing transcript, never re-billed) so no call is abandoned silently. The
    # window keeps very old failures for the operator's own «تحلیل مجدد» action.
    call_recovery_enabled: bool = True
    call_recovery_window_days: int = Field(default=30, ge=1, le=365)
    llm_poll_interval_seconds: float = Field(default=2.0, ge=0.25, le=60.0)
    outbox_dispatch_interval_seconds: float = Field(default=1.0, ge=0.25, le=30.0)
    # Runtime carrier only — set from admin Settings via resolve_provider_settings.
    openai_api_key: str | None = None
    active_ai_provider: AI_PROVIDER | Literal["local"] = "aiservice"
    analysis_provider: AI_PROVIDER = "aiservice"
    assistant_provider: AI_PROVIDER = "aiservice"
    coach_provider: AI_PROVIDER = "aiservice"
    meeting_provider: AI_PROVIDER = "aiservice"
    correction_provider: AI_PROVIDER = "aiservice"
    decision_provider: AI_PROVIDER = "aiservice"
    embedding_provider: AI_PROVIDER = "aiservice"
    ninerouter_base_url: str = "http://127.0.0.1:20128"
    ninerouter_api_key: str | None = None
    ninerouter_connect_timeout_seconds: float = Field(default=15.0, ge=1.0, le=60.0)
    ninerouter_read_timeout_seconds: float = Field(default=300.0, ge=10.0, le=3600.0)
    ninerouter_direct_prompt: str = ""
    bifrost_base_url: str = "http://127.0.0.1:8080"
    bifrost_api_key: str | None = None
    bifrost_connect_timeout_seconds: float = Field(default=15.0, ge=1.0, le=60.0)
    bifrost_read_timeout_seconds: float = Field(default=300.0, ge=10.0, le=3600.0)
    openai_base_url: str = "https://api.openai.com"
    openai_connect_timeout_seconds: float = Field(default=15.0, ge=1.0, le=60.0)
    openai_read_timeout_seconds: float = Field(default=300.0, ge=10.0, le=3600.0)
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_api_key: str | None = None
    deepseek_connect_timeout_seconds: float = Field(default=15.0, ge=1.0, le=60.0)
    deepseek_read_timeout_seconds: float = Field(default=300.0, ge=10.0, le=3600.0)
    openai_direct_prompt: str = ""

    smtp_url: str | None = None
    notify_from_email: str = "noreply@example.com"
    balance_low_threshold_seconds: int = 600

    smsir_api_key: str | None = None
    smsir_verify_template_id: int | None = None
    smsir_base_url: str = "https://api.sms.ir/v1"
    # Jalase-Negar store billing (server-side purchase verification).  Bazaar: OAuth2 client of the
    # Developer API plus the refresh token from the one-time authorization; Myket: the
    # X-Access-Token from the developer console settings.  Never logged.
    jalase_android_package: str = "app.jalasenegar.jalase_negar"
    bazaar_client_id: str | None = None
    bazaar_client_secret: str | None = None
    bazaar_refresh_token: str | None = None
    myket_access_token: str | None = None
    zarinpal_merchant_id: str | None = None
    zarinpal_sandbox: bool = False
    public_app_url: str = "http://localhost:5173"
    sales_notification_email: str | None = None
    support_email: str | None = None

    public_base_url: str = "http://localhost:8000"
    # Internal base URL for signed assistant-tool webhooks; unset runs tools in-process.
    tool_gateway_url: str | None = None
    tool_gateway_timeout_seconds: float = Field(default=130.0, ge=1, le=900)
    cors_origins: str = ""
    worker_metrics_port: int = 9100
    metrics_token: str | None = None
    mcp_internal_token: str | None = None
    audio_presign_ttl_seconds: int = 60
    storage_backend: Literal["s3", "memory"] = "s3"
    queue_backend: Literal["redis", "memory"] = "redis"

    # Export center: durable extraction jobs write a temporary bundle to object storage.
    export_center_enabled: bool = True
    export_artifact_ttl_days: int = Field(default=7, ge=1, le=90)
    export_max_calls: int = Field(default=2000, ge=1, le=20000)
    export_max_meetings: int = Field(default=200, ge=1, le=5000)
    export_max_report_runs: int = Field(default=500, ge=1, le=5000)
    export_max_bytes: int = Field(default=10 * 1024**3, ge=1024**2)
    export_daily_jobs_per_user: int = Field(default=10, ge=1, le=1000)
    export_active_jobs_per_tenant: int = Field(default=2, ge=1, le=50)
    # A hung listing query must fail the job with worker_timeout, not stall it silently.
    export_query_timeout_seconds: int = Field(default=120, ge=10, le=600)

    rate_limit_uploads_per_minute: int = 30
    rate_limit_reads_per_minute: int = 120
    rate_limit_meeting_chunks_per_minute: int = Field(default=240, ge=10, le=6000)
    rate_limit_meeting_pairing_per_minute: int = Field(default=10, ge=1, le=600)
    rate_limit_public_assistant_per_minute: int = Field(default=8, ge=1, le=120)
    meeting_chunk_max_bytes: int = Field(default=8 * 1024 * 1024, ge=64 * 1024, le=64 * 1024 * 1024)
    meeting_chunk_seconds_target: int = Field(default=60, ge=10, le=300)
    meeting_chunk_seconds_max: int = Field(default=90, ge=10, le=600)
    meeting_token_limit: int = Field(default=5, ge=1, le=50)
    meeting_pairing_ttl_minutes: int = Field(default=15, ge=1, le=120)
    meeting_min_balance_seconds: int = Field(default=600, ge=0)
    meeting_reserve_block_seconds: int = Field(default=1800, ge=60)
    meeting_abandoned_after_hours: int = Field(default=6, ge=1, le=168)
    meeting_max_duration_ms: int = Field(default=12 * 3600 * 1000, ge=60_000)
    meeting_transcript_max_chars: int = Field(default=2_000_000, ge=10_000)
    # Speaker profiles (people and voiceprints from the Jalase-Negar app). The key is one Fernet
    # key, or several separated by commas: the first encrypts, all of them decrypt (rotation).
    voiceprint_encryption_key: str | None = None
    speaker_max_profiles_per_user: int = Field(default=100, ge=1, le=2000)
    speaker_max_voiceprints_per_profile: int = Field(default=24, ge=1, le=200)
    speaker_sync_page_size: int = Field(default=100, ge=10, le=500)
    speaker_tombstone_days: int = Field(default=90, ge=1, le=3650)
    rate_limit_speaker_sync_per_minute: int = Field(default=60, ge=5, le=1200)
    webhook_max_per_tenant: int = 10
    webhook_auto_disable_failures: int = 10
    webhook_delivery_retention_days: int = 30
    # Per-call pipeline history. Only settled rows are removed, and the usage horizon stays
    # above a year so the current annual plan window is always fully countable.
    pipeline_job_retention_days: int = Field(default=90, ge=1, le=3650)
    processing_event_retention_days: int = Field(default=90, ge=1, le=3650)
    analysis_step_retention_days: int = Field(default=180, ge=1, le=3650)
    ai_usage_event_retention_days: int = Field(default=730, ge=365, le=3650)

    max_upload_bytes: int = 512 * 1024 * 1024
    # CSV contact imports are small; the body limit alone would allow a 640 MB multipart upload.
    max_contacts_import_bytes: int = Field(default=10 * 1024 * 1024, ge=1024, le=64 * 1024 * 1024)
    max_extracted_audio_bytes: int = 512 * 1024 * 1024
    # Request-body ceilings enforced before routing (app/body_limit.py). JSON, form and text
    # bodies are parsed in memory, so they stay small; multipart uploads get the absolute
    # ceiling and are then checked against their own limits by the handler.
    max_json_body_bytes: int = Field(default=8 * 1024 * 1024, ge=1024, le=64 * 1024 * 1024)
    max_request_bytes: int = Field(default=640 * 1024 * 1024, ge=1024)
    max_module_release_bytes: int = 200 * 1024 * 1024
    # Jalase-Negar Android releases: the APK is checked with aapt2 and apksigner, and only a
    # signing certificate listed here (comma separated SHA-256 fingerprints) is accepted.
    max_jalase_negar_apk_bytes: int = 200 * 1024 * 1024
    jalase_negar_apk_cert_sha256: str = ""
    # Windows and macOS installers uploaded for the public download dialog.
    max_jalase_negar_desktop_bytes: int = 600 * 1024 * 1024
    jalase_negar_aapt2_path: str = "aapt2"
    jalase_negar_apksigner_path: str = "apksigner"
    jalase_negar_orphan_grace_minutes: int = Field(default=120, ge=10, le=10_080)
    # ML model registry (`ml-models/` in the main bucket). Publishing is closed until the platform
    # tenant that owns the publisher API key is named here.
    ml_publisher_tenant_id: UUID | None = None
    max_ml_model_bytes: int = Field(default=512 * 1024 * 1024, ge=1024)
    ml_model_prev_retention_hours: int = Field(default=72, ge=0, le=8_760)
    ml_publish_per_hour: int = Field(default=20, ge=1, le=1_000)
    ml_model_orphan_grace_minutes: int = Field(default=120, ge=10, le=10_080)
    max_archive_compression_ratio: int = Field(default=100, ge=1, le=1000)
    min_billable_seconds: int = 30
    duration_mismatch_tolerance: float = Field(default=0.2, ge=0.0, le=1.0)

    service_name: str = "api"
    log_level: str = "INFO"

    # Admin log console. Loki already receives every container's stdout/stderr through the
    # promtail `docker_sd` scrape, so the API queries it instead of mounting the Docker socket.
    # An empty URL disables the source and the panel shows an actionable configuration hint.
    loki_url: str = "http://loki:3100"
    logs_query_timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)
    logs_max_lines: int = Field(default=5000, ge=100, le=20000)
    logs_max_window_hours: int = Field(default=168, ge=1, le=720)
    logs_platform_container_regex: str = "cbi-.*"
    # The AI service may run as its own compose project on the same Docker host; when it does,
    # promtail labels its containers too and this regex picks them up.
    logs_aiservice_container_regex: str = "(persian-asr|aiservice|asr)-.*"
    # The AI console keeps its own in-process buffer (remote host). These bound the proxy call.
    aiservice_logs_timeout_seconds: float = Field(default=5.0, ge=1.0, le=30.0)

    @field_validator(
        "voicesanj_api_key",
        "openai_api_key",
        "asr_provider_api_key",
        "decision_api_key",
        "ninerouter_api_key",
        "bifrost_api_key",
        mode="before",
    )
    @classmethod
    def _normalize_provider_api_keys(cls, value: object) -> object:
        if value is None:
            return None
        if not isinstance(value, str):
            return value
        normalized = normalize_api_key(value)
        return normalized or None

    @field_validator("smsir_verify_template_id", mode="before")
    @classmethod
    def _normalize_optional_integer(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("ml_publisher_tenant_id", "asr_stream_lab_tenant_id", mode="before")
    @classmethod
    def _normalize_optional_uuid(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def llama_urls(self) -> list[str]:
        return [u.strip().rstrip("/") for u in self.llama_server_urls.split(",") if u.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()
        ]

    @property
    def presign_endpoint(self) -> str:
        """Browsers cannot resolve the compose-internal MinIO host (§11)."""
        return self.minio_public_endpoint or self.minio_endpoint

    @property
    def dev_otp_visible(self) -> bool:
        """True only for an explicit local development run (never in production)."""
        return self.environment == "development" and self.allow_insecure_dev

    @model_validator(mode="after")
    def _reject_insecure_production(self) -> Self:
        if self.environment != "production":
            return self
        weak = [
            name
            for name, value in (
                ("JWT_SECRET", self.jwt_secret),
                ("API_KEY_PEPPER", self.api_key_pepper),
            )
            if value in INSECURE_DEFAULTS or len(value) < 32
        ]
        if weak:
            raise ValueError(f"{', '.join(weak)} must be set to a value of at least 32 characters")
        if self.jwt_secret == self.api_key_pepper:
            raise ValueError("JWT_SECRET and API_KEY_PEPPER must be different values")
        platform_key = (self.platform_secrets_key or "").strip()
        if not platform_key:
            raise ValueError("PLATFORM_SECRETS_KEY is required in production")
        try:
            Fernet(platform_key.encode("ascii"))
        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            raise ValueError("PLATFORM_SECRETS_KEY must be a valid Fernet key") from exc
        if self.minio_secret_key == "cbi-secret" or len(self.minio_secret_key) < 8:
            raise ValueError("MINIO_SECRET_KEY must be set to a strong value in production")
        if not self.metrics_token or len(self.metrics_token) < 32:
            raise ValueError("METRICS_TOKEN must be set to at least 32 characters in production")
        if self.mcp_internal_token and len(self.mcp_internal_token) < 32:
            raise ValueError("MCP_INTERNAL_TOKEN must be at least 32 characters when set")
        if not self.cors_origin_list:
            raise ValueError("CORS_ORIGINS must list the panel origins in production")
        if self.tenant_databases_enabled:
            if self.service_name == "worker-provision" and not self.provisioner_database_url:
                raise ValueError("PROVISIONER_DATABASE_URL is required for tenant databases")
            if not self.tenant_database_master_key:
                raise ValueError("TENANT_DATABASE_MASTER_KEY is required for tenant databases")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
