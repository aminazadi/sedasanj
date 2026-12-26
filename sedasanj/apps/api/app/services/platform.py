from __future__ import annotations

import asyncio
import ipaddress
import json
import re
import socket
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings, normalize_api_key
from app.db import get_sessionmaker
from app.models import KpiConfiguration, PlatformSetting, Tenant
from app.services.ai_gateways import BIFROST, DEEPSEEK, NINE_ROUTER, OPENAI, is_direct
from app.services.audio import DENOISER_MODELS, ENHANCEMENT_MODELS
from app.services.platform_secrets import decrypt_secret, secret_storage_error
from app.services.provider_errors import ProviderError
from worker_llm.client import load_prompt

EXTRACT_PROMPT_KEY = "extract-fa-v3-prompt"
ASSISTANT_INSTRUCTIONS_KEY = "assistant-instructions"
PUBLIC_ASSISTANT_INSTRUCTIONS_KEY = "public-assistant-instructions"
# Lives in a subfolder so it is not offered as an analysis prompt_version.
PUBLIC_ASSISTANT_SEED_VERSION = "public-assistant/public-assistant-seed-fa-v1"
COACH_PROMPT_KEY = "operator-coach-prompt"
# Lives in a subfolder so it is not offered as an analysis prompt_version.
COACH_PROMPT_VERSION = "coach/operator-coach-fa-v1"
MEETING_PROMPT_KEY = "meeting-minutes-prompt"
MEETING_PROMPT_VERSION = "meetings/minutes-fa-v1"
CONTACT_SUMMARY_PROMPT_KEY = "contact-summary-prompt"
CONTACT_SUMMARY_PROMPT_VERSION = "contact-summary/contact-summary-fa-v1"
OVERRIDE_KEYS = (
    "asr_model",
    "llm_provider",
    "llm_model",
    "chat_model",
    "prompt_version",
    "api_key",
    "voicesanj_base_url",
    "asr_provider",
    "asr_base_url",
    "asr_api_key",
    "call_asr_mode",
    "call_asr_profile",
    "call_asr_telephony_threshold",
    "call_asr_fallback_models",
    "call_asr_model",
    "audio_preprocessing_enabled",
    "audio_denoiser_model",
    "audio_enhancement_model",
    "audio_target_loudness_lufs",
    "audio_max_gain_db",
    "mono_diarization_enabled",
    "voice_sentiment_enabled",
    "voice_sentiment_model",
    "voice_sentiment_timeout_seconds",
    "voice_sentiment_max_concurrent_jobs",
    "diarization_model",
    "diarization_provider",
    "bifrost_diarization_model",
    "ninerouter_diarization_model",
    "turn_min_seconds",
    "turn_padding_seconds",
    "turn_merge_gap_ms",
    "analysis_concurrency",
    "llm_max_tokens",
    "decision_model",
    "decision_fallback_model",
    "decision_confidence_threshold",
    "decision_api_key",
    "embedding_base_url",
    "embedding_api_key",
    "embedding_model",
    "chat_route",
    "assistant_tool_mode",
    "assistant_max_tool_calls",
    "assistant_max_discovery_rounds",
    "assistant_parallel_tools",
    "assistant_enabled_tools",
    "assistant_export_ttl_minutes",
    "correction_enabled",
    "correction_mode",
    "correction_audio_models",
    "correction_text_models",
    "correction_prompt",
    "correction_strictness",
    "correction_max_uncertain_ratio",
    "correction_timeout_seconds",
    "correction_max_retries",
    "correction_failure_policy",
    "contact_summary_include_notes",
    "contact_summary_include_crm",
    "contact_summary_context_chars",
    "asr_ai_provider",
    "asr_chain",
    "analysis_provider",
    "assistant_provider",
    "correction_provider",
    "decision_provider",
    "embedding_provider",
    "ninerouter_base_url",
    "ninerouter_api_key",
    "ninerouter_connect_timeout_seconds",
    "ninerouter_read_timeout_seconds",
    "ninerouter_asr_model",
    "ninerouter_analysis_model",
    "ninerouter_assistant_model",
    "ninerouter_correction_models",
    "ninerouter_decision_model",
    "ninerouter_embedding_model",
    "ninerouter_direct_asr_prompt",
    "ninerouter_direct_analysis_prompt",
    "ninerouter_direct_assistant_prompt",
    "ninerouter_direct_correction_prompt",
    "ninerouter_direct_decision_prompt",
    "analysis_chain",
    "assistant_chain",
    "correction_chain",
    "decision_chain",
    "bifrost_base_url",
    "bifrost_api_key",
    "bifrost_connect_timeout_seconds",
    "bifrost_read_timeout_seconds",
    "bifrost_asr_model",
    "bifrost_analysis_model",
    "bifrost_assistant_model",
    "bifrost_correction_models",
    "bifrost_coach_model",
    "bifrost_meeting_model",
    "bifrost_decision_model",
    "bifrost_embedding_model",
    "openai_base_url",
    "openai_api_key",
    "openai_connect_timeout_seconds",
    "openai_read_timeout_seconds",
    "openai_asr_model",
    "openai_analysis_model",
    "openai_assistant_model",
    "openai_correction_models",
    "openai_coach_model",
    "openai_meeting_model",
    "openai_decision_model",
    "openai_embedding_model",
    "openai_diarization_model",
    "deepseek_base_url",
    "deepseek_api_key",
    "deepseek_connect_timeout_seconds",
    "deepseek_read_timeout_seconds",
    "deepseek_asr_model",
    "deepseek_analysis_model",
    "deepseek_assistant_model",
    "deepseek_correction_models",
    "deepseek_coach_model",
    "deepseek_meeting_model",
    "deepseek_decision_model",
    "deepseek_embedding_model",
    "deepseek_diarization_model",
    "coach_enabled",
    "coach_provider",
    "coach_route",
    "coach_model",
    "coach_history_limit",
    "coach_min_duration_seconds",
    "ninerouter_coach_model",
    "ninerouter_direct_coach_prompt",
    "coach_chain",
    "jalase_standalone_enabled",
    "jalase_tokens_per_hour",
    "jalase_reward_cap_percent",
    "jalase_invite_tokens",
    "meeting_provider",
    "meeting_route",
    "meeting_model",
    "meeting_block_chars",
    "ninerouter_meeting_model",
    "ninerouter_direct_meeting_prompt",
    "meeting_chain",
    "contact_summary_enabled",
    "contact_summary_provider",
    "contact_summary_route",
    "contact_summary_model",
    "contact_summary_history_limit",
    "ninerouter_contact_summary_model",
    "ninerouter_direct_contact_summary_prompt",
    "bifrost_contact_summary_model",
    "openai_contact_summary_model",
    "deepseek_contact_summary_model",
    "contact_summary_chain",
)

# AISERVICE exposes exactly one endpoint per capability. Gateway access is a provider
# choice (`<capability>_provider`), never a path under the AISERVICE base URL.
AISERVICE_PATHS = {
    "asr": "/v1/audio/transcriptions",
    "analysis": "/v1/chat/tasks",
    "decision": "/v1/decisions",
    "embedding": "/v1/embeddings",
}

# Chat-shaped capabilities keep one legitimate choice: run through the durable queue or
# answer synchronously. This is an execution mode, not a provider.
CHAT_EXECUTION_PATHS = {
    "durable": "/v1/chat/tasks",
    "synchronous": "/v1/chat/completions",
}


def _chat_path(execution: str) -> str:
    """Resolve the chat execution mode; unknown legacy values fall back to the queue."""
    return CHAT_EXECUTION_PATHS.get(execution, CHAT_EXECUTION_PATHS["durable"])


__all__ = (
    "AISERVICE_PATHS",
    "CHAT_EXECUTION_PATHS",
    "OVERRIDE_KEYS",
    "effective_models",
    "capability_model",
    "effective_extract_prompt",
    "effective_assistant_instructions",
    "effective_public_assistant_instructions",
    "effective_coach_prompt",
    "effective_meeting_minutes_prompt",
    "effective_contact_summary_prompt",
    "mask_api_key",
    "normalize_api_key",
    "resolve_provider_settings",
    "settings_public_view",
)


def capability_model(values: dict[str, str], capability: str) -> str:
    provider_key = "asr_ai_provider" if capability == "asr" else f"{capability}_provider"
    provider = values.get(provider_key, "aiservice")
    if is_direct(provider):
        if provider == BIFROST.provider:
            prefix = "bifrost"
        elif provider == OPENAI.provider:
            prefix = "openai"
        elif provider == DEEPSEEK.provider:
            prefix = "deepseek"
        else:
            prefix = "ninerouter"
        return values.get(f"{prefix}_{capability}_model", "")
    return values.get(
        {
            "asr": "asr_model",
            "analysis": "llm_model",
            "assistant": "chat_model",
            "coach": "coach_model",
            "meeting": "meeting_model",
            "contact_summary": "contact_summary_model",
            "decision": "decision_model",
            "embedding": "embedding_model",
        }.get(capability, ""),
        "",
    )


async def effective_extract_prompt(session: AsyncSession, prompt_version: str) -> str:
    """Return the admin-managed main prompt, falling back to its packaged default."""
    if prompt_version == "extract-fa-v3":
        if get_settings().tenant_databases_enabled:
            async with get_sessionmaker()() as control:
                row = await control.get(PlatformSetting, EXTRACT_PROMPT_KEY)
        else:
            row = await session.get(PlatformSetting, EXTRACT_PROMPT_KEY)
        prompt = (
            row.value.strip()
            if row is not None and row.value.strip()
            else load_prompt(prompt_version)
        )
        configuration = (
            await session.execute(
                select(KpiConfiguration)
                .where(KpiConfiguration.active.is_(True))
                .order_by(KpiConfiguration.version.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if configuration is not None:
            stages = ", ".join(configuration.settings.get("funnel_stages", []))
            objections = ", ".join(configuration.settings.get("objection_taxonomy", []))
            return (
                f"{prompt}\n\nActive sales taxonomy version: "
                f"{configuration.settings.get('taxonomy_version', 1)}. "
                f"Allowed funnel_stage values: {stages}. "
                f"Allowed objection values: {objections}. Use other for an unmatched objection."
            )
        return prompt
    return load_prompt(prompt_version)


async def effective_assistant_instructions(session: AsyncSession) -> str:
    if get_settings().tenant_databases_enabled:
        async with get_sessionmaker()() as control:
            row = await control.get(PlatformSetting, ASSISTANT_INSTRUCTIONS_KEY)
    else:
        row = await session.get(PlatformSetting, ASSISTANT_INSTRUCTIONS_KEY)
    return row.value.strip() if row is not None else ""


async def effective_public_assistant_instructions(session: AsyncSession) -> str:
    """Admin-managed instructions for the public (unauthenticated) assistant widget.

    Falls back to the packaged seed description of SedaSanj/Jalase-Negar, unlike
    `effective_assistant_instructions` which has no packaged default.
    """
    if get_settings().tenant_databases_enabled:
        async with get_sessionmaker()() as control:
            row = await control.get(PlatformSetting, PUBLIC_ASSISTANT_INSTRUCTIONS_KEY)
    else:
        row = await session.get(PlatformSetting, PUBLIC_ASSISTANT_INSTRUCTIONS_KEY)
    if row is not None and row.value.strip():
        return row.value.strip()
    return load_prompt(PUBLIC_ASSISTANT_SEED_VERSION)


async def effective_coach_prompt(session: AsyncSession) -> str:
    """Return the admin-managed coach prompt, falling back to the packaged default."""
    if get_settings().tenant_databases_enabled:
        async with get_sessionmaker()() as control:
            row = await control.get(PlatformSetting, COACH_PROMPT_KEY)
    else:
        row = await session.get(PlatformSetting, COACH_PROMPT_KEY)
    if row is not None and row.value.strip():
        return row.value.strip()
    return load_prompt(COACH_PROMPT_VERSION)


async def jalase_standalone_enabled(session: AsyncSession) -> bool:
    """Return whether stand-alone Jalase-Negar sign-up is open (off by default)."""
    if get_settings().tenant_databases_enabled:
        async with get_sessionmaker()() as control:
            row = await control.get(PlatformSetting, "jalase_standalone_enabled")
    else:
        row = await session.get(PlatformSetting, "jalase_standalone_enabled")
    return row is not None and _as_bool(row.value)


DEFAULT_TOKENS_PER_HOUR = 40_000


async def jalase_tokens_per_hour(session: AsyncSession) -> int:
    """Tokens that count as one hour of meetings when the app shows what is left."""
    if get_settings().tenant_databases_enabled:
        async with get_sessionmaker()() as control:
            row = await control.get(PlatformSetting, "jalase_tokens_per_hour")
    else:
        row = await session.get(PlatformSetting, "jalase_tokens_per_hour")
    try:
        value = int(row.value) if row is not None else DEFAULT_TOKENS_PER_HOUR
    except ValueError:
        return DEFAULT_TOKENS_PER_HOUR
    return value if value >= 1_000 else DEFAULT_TOKENS_PER_HOUR


async def _int_setting(session: AsyncSession, key: str, default: int, low: int, high: int) -> int:
    if get_settings().tenant_databases_enabled:
        async with get_sessionmaker()() as control:
            row = await control.get(PlatformSetting, key)
    else:
        row = await session.get(PlatformSetting, key)
    try:
        value = int(row.value) if row is not None else default
    except ValueError:
        return default
    return value if low <= value <= high else default


async def jalase_reward_cap_percent(session: AsyncSession) -> int:
    """Most gift tokens (share of the plan's monthly allowance) a user can earn per month."""
    return await _int_setting(session, "jalase_reward_cap_percent", 20, 0, 100)


async def jalase_invite_tokens(session: AsyncSession) -> int:
    """Gift tokens each side of a friend invite receives; 0 turns invites off."""
    return await _int_setting(session, "jalase_invite_tokens", 20_000, 0, 1_000_000)


async def effective_meeting_minutes_prompt(session: AsyncSession) -> str:
    """Return the admin-managed meeting-minutes prompt, falling back to the packaged default."""
    if get_settings().tenant_databases_enabled:
        async with get_sessionmaker()() as control:
            row = await control.get(PlatformSetting, MEETING_PROMPT_KEY)
    else:
        row = await session.get(PlatformSetting, MEETING_PROMPT_KEY)
    if row is not None and row.value.strip():
        return row.value.strip()
    return load_prompt(MEETING_PROMPT_VERSION)


async def effective_contact_summary_prompt(session: AsyncSession) -> str:
    """Return the admin-managed contact-summary prompt, falling back to the packaged default."""
    if get_settings().tenant_databases_enabled:
        async with get_sessionmaker()() as control:
            row = await control.get(PlatformSetting, CONTACT_SUMMARY_PROMPT_KEY)
    else:
        row = await session.get(PlatformSetting, CONTACT_SUMMARY_PROMPT_KEY)
    if row is not None and row.value.strip():
        return row.value.strip()
    return load_prompt(CONTACT_SUMMARY_PROMPT_VERSION)


DEFAULT_TINYASR_MODEL = "tinyasr-en-fa-v1"


def local_asr_available(settings: Settings) -> bool:
    return settings.asr_engine not in {"voicesanj", "whisper"}


def validate_local_asr(settings: Settings, model: str) -> None:
    if not local_asr_available(settings):
        raise ProviderError(
            "call_asr_settings_invalid",
            "اجرای محلی در دسترس نیست. ابتدا موتور محلی را روی سرور فعال کنید.",
            retryable=False,
        )
    if "tinyasr" not in model.lower() or not re.fullmatch(r"[a-zA-Z0-9_.-]+", model):
        raise ProviderError(
            "call_asr_settings_invalid",
            "مدل TinyASR نصب‌شده روی پردازشگر را انتخاب کنید.",
            retryable=False,
        )


def _default_asr_model(settings: Settings) -> str:
    if settings.asr_engine == "tinyasr" and "tinyasr" not in settings.asr_model_name.lower():
        return DEFAULT_TINYASR_MODEL
    if settings.asr_engine == "voicesanj":
        return settings.voicesanj_asr_model
    if settings.asr_engine == "whisper":
        return settings.whisper_model
    return settings.asr_model_name


def _default_llm_model(settings: Settings) -> str:
    if settings.llm_client == "voicesanj":
        return settings.voicesanj_llm_model
    return settings.llm_model


def mask_api_key(value: str) -> str:
    secret = normalize_api_key(value)
    if not secret:
        return ""
    if len(secret) <= 4:
        return "••••"
    return f"••••{secret[-4:]}"


def _reject_unsafe_provider_address(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    """Metadata, link-local and reserved ranges are never provider endpoints.

    Loopback and RFC1918 stay allowed: on-prem deployments run the ASR/LLM next to the API,
    and the URL is set by a super admin, not by tenant input.
    """
    if ip.is_loopback:
        # On-prem installs run the model server on the same host (127.0.0.1 / ::1).
        return
    if ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved:
        raise ValueError("آدرس IP سرویس معتبر نیست")


def normalize_provider_base_url(raw: str) -> str:
    """Accept only a scheme and host/IP (optional port), never a path or credentials."""
    value = raw.strip()
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("آدرس سرویس معتبر نیست") from exc
    host = parsed.hostname
    if (
        parsed.scheme not in {"http", "https"}
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
        or "?" in value
        or "#" in value
        or any(char.isspace() for char in value)
        or port == 0
    ):
        raise ValueError("فقط آدرس پایه شامل http(s)، دامنه یا IP و پورت اختیاری مجاز است")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        if len(host) > 253 or any(
            not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
            for label in host.split(".")
        ):
            raise ValueError("دامنه سرویس معتبر نیست") from None
    else:
        _reject_unsafe_provider_address(ip)
    authority = f"[{host}]" if ":" in host else host
    if port is not None:
        authority += f":{port}"
    normalized = f"{parsed.scheme}://{authority}"
    if normalized == "http://aiservice.voicesanj.ir":
        return "https://aiservice.voicesanj.ir"
    return normalized


async def assert_provider_host_public(raw: str) -> None:
    """Resolve the provider host and refuse metadata/link-local answers.

    `normalize_provider_base_url` only sees literal IPs; a name like `metadata.google.internal`
    would otherwise pass the syntax check and reach the instance metadata service.

    A name that does not resolve yet is accepted: split-horizon DNS may only answer from the
    deployment network, and the admin is the only one who can set this value.
    """
    host = urlsplit(raw).hostname
    if not host:
        raise ValueError("آدرس سرویس معتبر نیست")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            infos = await asyncio.to_thread(socket.getaddrinfo, host, None, type=socket.SOCK_STREAM)
        except OSError:
            return
        for info in infos:
            _reject_unsafe_provider_address(ipaddress.ip_address(info[4][0]))
    else:
        _reject_unsafe_provider_address(ip)


async def effective_models(session: AsyncSession) -> dict[str, str]:
    """Admin-managed model settings (§ admin panel) with env defaults as fallback.

    The provider `api_key` is settings-only: env `VOICESANJ_API_KEY` is ignored.
    """
    settings = get_settings()
    values = {
        "asr_model": _default_asr_model(settings),
        "llm_provider": "voicesanj",
        "llm_model": _default_llm_model(settings),
        "chat_model": _default_llm_model(settings),
        "prompt_version": settings.prompt_version,
        "api_key": "",
        "voicesanj_base_url": settings.voicesanj_base_url,
        "asr_provider": "voicesanj",
        "asr_base_url": settings.voicesanj_base_url,
        "asr_api_key": "",
        "call_asr_mode": settings.call_asr_mode,
        "call_asr_profile": settings.call_asr_profile,
        "call_asr_telephony_threshold": (
            str(settings.call_asr_telephony_threshold)
            if settings.call_asr_telephony_threshold is not None
            else ""
        ),
        "call_asr_fallback_models": json.dumps(settings.call_asr_fallback_models),
        "call_asr_model": settings.call_asr_model,
        "audio_preprocessing_enabled": str(settings.audio_preprocessing_enabled).lower(),
        "audio_denoiser_model": settings.audio_denoiser_model,
        "audio_enhancement_model": settings.audio_enhancement_model,
        "audio_target_loudness_lufs": str(settings.audio_target_loudness_lufs),
        "audio_max_gain_db": str(settings.audio_max_gain_db),
        "analysis_concurrency": str(settings.analysis_concurrency),
        "llm_max_tokens": str(settings.llm_max_tokens),
        "mono_diarization_enabled": str(settings.mono_diarization_enabled).lower(),
        "voice_sentiment_enabled": str(settings.voice_sentiment_enabled).lower(),
        "voice_sentiment_model": settings.voice_sentiment_model,
        "voice_sentiment_timeout_seconds": str(settings.voice_sentiment_timeout_seconds),
        "voice_sentiment_max_concurrent_jobs": str(settings.max_concurrent_emotion_jobs),
        "diarization_model": settings.diarization_model,
        "diarization_provider": "aiservice",
        "bifrost_diarization_model": "",
        "ninerouter_diarization_model": "",
        "turn_min_seconds": str(settings.turn_min_seconds),
        "turn_padding_seconds": str(settings.turn_padding_seconds),
        "turn_merge_gap_ms": str(settings.turn_merge_gap_ms),
        "decision_model": "gliner2_5_multi_decide",
        "decision_fallback_model": "laya_multilingual",
        "decision_confidence_threshold": "0.72",
        "decision_api_key": "",
        "embedding_base_url": settings.embedding_base_url or settings.voicesanj_base_url,
        "embedding_api_key": "",
        "embedding_model": settings.embedding_model,
        "chat_route": "durable",
        "coach_route": "durable",
        "assistant_tool_mode": "auto",
        "assistant_max_tool_calls": "4",
        "assistant_max_discovery_rounds": "2",
        "assistant_parallel_tools": "2",
        "assistant_export_ttl_minutes": str(settings.assistant_export_ttl_minutes),
        "assistant_enabled_tools": json.dumps(
            [
                "search_calls",
                "get_call_details",
                "search_transcripts",
                "search_knowledge",
                "get_call_analysis",
                "get_call_analytics",
                "get_operator_performance",
                "visualize_statistics",
                "export_data",
            ]
        ),
        "correction_enabled": "true",
        "correction_mode": "two_stage",
        "correction_audio_models": json.dumps([_default_asr_model(settings)]),
        "correction_text_models": json.dumps([_default_llm_model(settings)]),
        "correction_prompt": settings.correction_prompt,
        "correction_strictness": "strict",
        "correction_max_uncertain_ratio": "0.25",
        "correction_timeout_seconds": "1800",
        "correction_max_retries": "3",
        "correction_failure_policy": "continue_with_source",
        "asr_ai_provider": "aiservice",
        "contact_summary_include_notes": "true",
        "contact_summary_include_crm": "true",
        "contact_summary_context_chars": "12000",
        "asr_chain": "",
        "analysis_provider": "aiservice",
        "assistant_provider": "aiservice",
        "correction_provider": "aiservice",
        "decision_provider": "aiservice",
        "embedding_provider": "aiservice",
        "ninerouter_base_url": "http://127.0.0.1:20128",
        "ninerouter_api_key": "",
        "ninerouter_connect_timeout_seconds": "15",
        "ninerouter_read_timeout_seconds": "300",
        "ninerouter_asr_model": "",
        "ninerouter_analysis_model": "",
        "ninerouter_assistant_model": "",
        "ninerouter_correction_models": "[]",
        "ninerouter_decision_model": "",
        "ninerouter_embedding_model": "",
        "ninerouter_direct_asr_prompt": "",
        "ninerouter_direct_analysis_prompt": "",
        "ninerouter_direct_assistant_prompt": "",
        "analysis_chain": "",
        "assistant_chain": "",
        "correction_chain": "",
        "decision_chain": "",
        "ninerouter_direct_correction_prompt": "",
        "ninerouter_direct_decision_prompt": "",
        "coach_enabled": "true",
        "coach_provider": "aiservice",
        "coach_model": "",
        "coach_history_limit": "8",
        "coach_min_duration_seconds": "30",
        "ninerouter_coach_model": "",
        "ninerouter_direct_coach_prompt": "",
        "coach_chain": "",
        "jalase_standalone_enabled": "false",
        "jalase_tokens_per_hour": "40000",
        "jalase_reward_cap_percent": "20",
        "jalase_invite_tokens": "20000",
        "meeting_provider": "aiservice",
        "meeting_route": "durable",
        "meeting_model": "",
        "meeting_block_chars": "12000",
        "ninerouter_meeting_model": "",
        "ninerouter_direct_meeting_prompt": "",
        "meeting_chain": "",
        "contact_summary_enabled": "true",
        "contact_summary_provider": "aiservice",
        "contact_summary_route": "durable",
        "contact_summary_model": "",
        "contact_summary_history_limit": "20",
        "ninerouter_contact_summary_model": "",
        "ninerouter_direct_contact_summary_prompt": "",
        "contact_summary_chain": "",
        "bifrost_base_url": "http://127.0.0.1:8080",
        "bifrost_api_key": "",
        "bifrost_connect_timeout_seconds": "15",
        "bifrost_read_timeout_seconds": "300",
        "bifrost_asr_model": "",
        "bifrost_analysis_model": "",
        "bifrost_assistant_model": "",
        "bifrost_correction_models": "[]",
        "bifrost_coach_model": "",
        "bifrost_meeting_model": "",
        "bifrost_contact_summary_model": "",
        "bifrost_decision_model": "",
        "bifrost_embedding_model": "",
        "openai_base_url": "https://api.openai.com",
        "openai_api_key": "",
        "openai_connect_timeout_seconds": "15",
        "openai_read_timeout_seconds": "300",
        "openai_asr_model": "",
        "openai_analysis_model": "",
        "openai_assistant_model": "",
        "openai_correction_models": "[]",
        "openai_coach_model": "",
        "openai_meeting_model": "",
        "openai_contact_summary_model": "",
        "openai_decision_model": "",
        "openai_embedding_model": "",
        "openai_diarization_model": "",
        "deepseek_base_url": "https://api.deepseek.com",
        "deepseek_api_key": "",
        "deepseek_connect_timeout_seconds": "15",
        "deepseek_read_timeout_seconds": "300",
        "deepseek_asr_model": "",
        "deepseek_analysis_model": "",
        "deepseek_assistant_model": "",
        "deepseek_correction_models": "[]",
        "deepseek_coach_model": "",
        "deepseek_meeting_model": "",
        "deepseek_contact_summary_model": "",
        "deepseek_decision_model": "",
        "deepseek_embedding_model": "",
        "deepseek_diarization_model": "",
    }
    settings_session = session
    if get_settings().tenant_databases_enabled:
        settings_session = get_sessionmaker()()
    try:
        scalar_rows = (
            await settings_session.execute(
                select(PlatformSetting).where(PlatformSetting.key.in_(OVERRIDE_KEYS))
            )
        ).scalars()
    finally:
        if settings_session is not session:
            await settings_session.close()
    rows = scalar_rows.all() if hasattr(scalar_rows, "all") else list(scalar_rows)
    row_keys = {row.key for row in rows}
    values["ninerouter_configuration_error"] = ""
    values["bifrost_configuration_error"] = ""
    values["openai_configuration_error"] = ""
    values["deepseek_configuration_error"] = ""
    for row in rows:
        if row.key in {
            "ninerouter_api_key",
            "bifrost_api_key",
            "openai_api_key",
            "deepseek_api_key",
        }:
            try:
                values[row.key] = decrypt_secret(row.value)
            except RuntimeError:
                values[row.key] = ""
                label = (
                    "9Router"
                    if row.key == "ninerouter_api_key"
                    else "Bifrost"
                    if row.key == "bifrost_api_key"
                    else "OpenAI"
                    if row.key == "openai_api_key"
                    else "DeepSeek"
                )
                values[row.key.removesuffix("_api_key") + "_configuration_error"] = (
                    f"کلید ذخیره‌شدهٔ {label} قابل خواندن نیست؛ "
                    "تنظیم کلید رمزنگاری سرور را بررسی کنید."
                )
        else:
            values[row.key] = (
                normalize_api_key(row.value)
                if row.key in {"api_key", "asr_api_key", "decision_api_key", "embedding_api_key"}
                else row.value
            )
    shared_key = normalize_api_key(values["api_key"])
    values["llm_provider"] = "voicesanj"
    values["asr_provider"] = "local" if values["asr_ai_provider"] == "local" else "voicesanj"
    if values["asr_provider"] == "local" and "asr_model" not in row_keys:
        values["asr_model"] = DEFAULT_TINYASR_MODEL
    values["asr_api_key"] = shared_key
    values["decision_api_key"] = shared_key
    values["embedding_api_key"] = shared_key
    values["asr_base_url"] = values["voicesanj_base_url"]
    values["embedding_base_url"] = values["voicesanj_base_url"]
    values["voicesanj_base_url"] = normalize_provider_base_url(values["voicesanj_base_url"])
    values["asr_base_url"] = normalize_provider_base_url(values["asr_base_url"])
    values["embedding_base_url"] = normalize_provider_base_url(values["embedding_base_url"])
    if "chat_model" not in row_keys:
        values["chat_model"] = values["llm_model"]
    if "coach_model" not in row_keys:
        values["coach_model"] = values["chat_model"]
    if "meeting_model" not in row_keys:
        values["meeting_model"] = values["chat_model"]
    if "contact_summary_model" not in row_keys:
        values["contact_summary_model"] = values["chat_model"]
    return values


async def settings_public_view(session: AsyncSession) -> dict[str, object]:
    """Settings payload safe for the admin UI (API key is never returned in full)."""
    # Local import: worker_llm.client is heavy and importing it at module scope
    # would pull the whole LLM client graph into every platform import.
    from worker_llm.client import available_prompt_versions

    values = await effective_models(session)
    api_key = values.pop("api_key", "") or ""
    asr_api_key = values.pop("asr_api_key", "") or ""
    decision_api_key = values.pop("decision_api_key", "") or ""
    embedding_api_key = values.pop("embedding_api_key", "") or ""
    return {
        "asr_model": values["asr_model"],
        "llm_provider": values["llm_provider"],
        "llm_model": values["llm_model"],
        "chat_model": values["chat_model"],
        "prompt_version": values["prompt_version"],
        "extract_prompt": await effective_extract_prompt(session, values["prompt_version"]),
        "assistant_instructions": await effective_assistant_instructions(session),
        "public_assistant_instructions": await effective_public_assistant_instructions(session),
        "coach_prompt": await effective_coach_prompt(session),
        "meeting_prompt": await effective_meeting_minutes_prompt(session),
        "contact_summary_prompt": await effective_contact_summary_prompt(session),
        "api_key_configured": bool(api_key.strip()),
        "api_key_hint": mask_api_key(api_key),
        "voicesanj_base_url": values["voicesanj_base_url"],
        "asr_provider": values["asr_provider"],
        "asr_base_url": values["asr_base_url"],
        "asr_api_key_configured": bool(asr_api_key.strip()),
        "asr_api_key_hint": mask_api_key(asr_api_key),
        "local_asr_available": local_asr_available(get_settings()),
        "call_asr_mode": values["call_asr_mode"],
        "call_asr_profile": values["call_asr_profile"],
        "call_asr_telephony_threshold": (
            float(values["call_asr_telephony_threshold"])
            if values["call_asr_telephony_threshold"]
            else None
        ),
        "call_asr_fallback_models": _string_list(values["call_asr_fallback_models"]),
        "call_asr_model": values["call_asr_model"],
        "audio_preprocessing_enabled": _as_bool(values["audio_preprocessing_enabled"]),
        "audio_denoiser_model": values["audio_denoiser_model"],
        "audio_enhancement_model": values["audio_enhancement_model"],
        "audio_target_loudness_lufs": float(values["audio_target_loudness_lufs"]),
        "audio_max_gain_db": float(values["audio_max_gain_db"]),
        "analysis_concurrency": int(values["analysis_concurrency"]),
        "llm_max_tokens": int(values["llm_max_tokens"]),
        "mono_diarization_enabled": _as_bool(values["mono_diarization_enabled"]),
        "voice_sentiment_enabled": _as_bool(values["voice_sentiment_enabled"]),
        "voice_sentiment_model": values["voice_sentiment_model"],
        "voice_sentiment_timeout_seconds": float(values["voice_sentiment_timeout_seconds"]),
        "voice_sentiment_max_concurrent_jobs": int(values["voice_sentiment_max_concurrent_jobs"]),
        "diarization_model": values["diarization_model"],
        "diarization_provider": values["diarization_provider"],
        "bifrost_diarization_model": values["bifrost_diarization_model"],
        "ninerouter_diarization_model": values["ninerouter_diarization_model"],
        "turn_min_seconds": float(values["turn_min_seconds"]),
        "turn_padding_seconds": float(values["turn_padding_seconds"]),
        "turn_merge_gap_ms": int(values["turn_merge_gap_ms"]),
        "decision_model": values["decision_model"],
        "decision_fallback_model": values["decision_fallback_model"],
        "decision_confidence_threshold": float(values["decision_confidence_threshold"]),
        "decision_api_key_configured": bool(decision_api_key.strip()),
        "decision_api_key_hint": mask_api_key(decision_api_key),
        "embedding_base_url": values["embedding_base_url"],
        "embedding_model": values["embedding_model"],
        "embedding_api_key_configured": bool(embedding_api_key.strip()),
        "embedding_api_key_hint": mask_api_key(embedding_api_key),
        "chat_route": values["chat_route"],
        "assistant_tool_mode": values["assistant_tool_mode"],
        "assistant_max_tool_calls": int(values["assistant_max_tool_calls"]),
        "assistant_max_discovery_rounds": int(values["assistant_max_discovery_rounds"]),
        "assistant_parallel_tools": int(values["assistant_parallel_tools"]),
        "assistant_export_ttl_minutes": int(values["assistant_export_ttl_minutes"]),
        "assistant_enabled_tools": _string_list(values["assistant_enabled_tools"]),
        "correction_enabled": _as_bool(values["correction_enabled"]),
        "correction_mode": values["correction_mode"],
        "correction_audio_models": _string_list(values["correction_audio_models"]),
        "correction_text_models": _string_list(values["correction_text_models"]),
        "correction_prompt": values["correction_prompt"],
        "correction_strictness": values["correction_strictness"],
        "correction_max_uncertain_ratio": float(values["correction_max_uncertain_ratio"]),
        "correction_timeout_seconds": int(values["correction_timeout_seconds"]),
        "correction_max_retries": int(values["correction_max_retries"]),
        "correction_failure_policy": values["correction_failure_policy"],
        "audio_denoiser_models": _audio_catalog(DENOISER_MODELS),
        "audio_enhancement_models": _audio_catalog(ENHANCEMENT_MODELS),
        "contact_summary_include_notes": _as_bool(values["contact_summary_include_notes"]),
        "contact_summary_include_crm": _as_bool(values["contact_summary_include_crm"]),
        "contact_summary_context_chars": int(values["contact_summary_context_chars"]),
        "asr_ai_provider": values["asr_ai_provider"],
        "asr_chain": values["asr_chain"],
        "analysis_provider": values["analysis_provider"],
        "assistant_provider": values["assistant_provider"],
        "correction_provider": values["correction_provider"],
        "decision_provider": values["decision_provider"],
        "embedding_provider": values["embedding_provider"],
        "ninerouter_base_url": values["ninerouter_base_url"],
        "ninerouter_configuration_error": values["ninerouter_configuration_error"]
        or secret_storage_error(),
        "ninerouter_api_key_configured": bool(values["ninerouter_api_key"].strip()),
        "ninerouter_api_key_hint": mask_api_key(values["ninerouter_api_key"]),
        "ninerouter_connect_timeout_seconds": int(values["ninerouter_connect_timeout_seconds"]),
        "ninerouter_read_timeout_seconds": int(values["ninerouter_read_timeout_seconds"]),
        "ninerouter_asr_model": values["ninerouter_asr_model"],
        "ninerouter_analysis_model": values["ninerouter_analysis_model"],
        "ninerouter_assistant_model": values["ninerouter_assistant_model"],
        "ninerouter_correction_models": _string_list(values["ninerouter_correction_models"]),
        "ninerouter_decision_model": values["ninerouter_decision_model"],
        "ninerouter_embedding_model": values["ninerouter_embedding_model"],
        "ninerouter_direct_asr_prompt": values["ninerouter_direct_asr_prompt"],
        "ninerouter_direct_analysis_prompt": values["ninerouter_direct_analysis_prompt"],
        "analysis_chain": values["analysis_chain"],
        "ninerouter_direct_assistant_prompt": values["ninerouter_direct_assistant_prompt"],
        "assistant_chain": values["assistant_chain"],
        "ninerouter_direct_correction_prompt": values["ninerouter_direct_correction_prompt"],
        "correction_chain": values["correction_chain"],
        "ninerouter_direct_decision_prompt": values["ninerouter_direct_decision_prompt"],
        "decision_chain": values["decision_chain"],
        "coach_enabled": _as_bool(values["coach_enabled"]),
        "coach_provider": values["coach_provider"],
        "coach_route": values["coach_route"],
        "coach_model": values["coach_model"],
        "coach_history_limit": int(values["coach_history_limit"]),
        "coach_min_duration_seconds": int(values["coach_min_duration_seconds"]),
        "ninerouter_coach_model": values["ninerouter_coach_model"],
        "ninerouter_direct_coach_prompt": values["ninerouter_direct_coach_prompt"],
        "coach_chain": values["coach_chain"],
        "jalase_standalone_enabled": _as_bool(values["jalase_standalone_enabled"]),
        "jalase_tokens_per_hour": int(values["jalase_tokens_per_hour"]),
        "jalase_reward_cap_percent": int(values["jalase_reward_cap_percent"]),
        "jalase_invite_tokens": int(values["jalase_invite_tokens"]),
        "meeting_provider": values["meeting_provider"],
        "meeting_route": values["meeting_route"],
        "meeting_model": values["meeting_model"],
        "meeting_block_chars": int(values["meeting_block_chars"]),
        "ninerouter_meeting_model": values["ninerouter_meeting_model"],
        "ninerouter_direct_meeting_prompt": values["ninerouter_direct_meeting_prompt"],
        "ninerouter_contact_summary_model": values["ninerouter_contact_summary_model"],
        "ninerouter_direct_contact_summary_prompt": (
            values["ninerouter_direct_contact_summary_prompt"]
        ),
        "meeting_chain": values["meeting_chain"],
        "contact_summary_enabled": _as_bool(values["contact_summary_enabled"]),
        "contact_summary_provider": values["contact_summary_provider"],
        "contact_summary_route": values["contact_summary_route"],
        "contact_summary_model": values["contact_summary_model"],
        "contact_summary_history_limit": int(values["contact_summary_history_limit"]),
        "contact_summary_chain": values["contact_summary_chain"],
        "bifrost_base_url": values["bifrost_base_url"],
        "bifrost_configuration_error": values["bifrost_configuration_error"]
        or secret_storage_error(),
        "bifrost_api_key_configured": bool(values["bifrost_api_key"].strip()),
        "bifrost_api_key_hint": mask_api_key(values["bifrost_api_key"]),
        "bifrost_connect_timeout_seconds": int(values["bifrost_connect_timeout_seconds"]),
        "bifrost_read_timeout_seconds": int(values["bifrost_read_timeout_seconds"]),
        "bifrost_asr_model": values["bifrost_asr_model"],
        "bifrost_analysis_model": values["bifrost_analysis_model"],
        "bifrost_assistant_model": values["bifrost_assistant_model"],
        "bifrost_correction_models": _string_list(values["bifrost_correction_models"]),
        "bifrost_coach_model": values["bifrost_coach_model"],
        "bifrost_meeting_model": values["bifrost_meeting_model"],
        "bifrost_contact_summary_model": values["bifrost_contact_summary_model"],
        "bifrost_decision_model": values["bifrost_decision_model"],
        "bifrost_embedding_model": values["bifrost_embedding_model"],
        "openai_base_url": values["openai_base_url"],
        "openai_configuration_error": values["openai_configuration_error"]
        or secret_storage_error(),
        "openai_api_key_configured": bool(values["openai_api_key"].strip()),
        "openai_api_key_hint": mask_api_key(values["openai_api_key"]),
        "openai_connect_timeout_seconds": int(values["openai_connect_timeout_seconds"]),
        "openai_read_timeout_seconds": int(values["openai_read_timeout_seconds"]),
        "openai_asr_model": values["openai_asr_model"],
        "openai_analysis_model": values["openai_analysis_model"],
        "openai_assistant_model": values["openai_assistant_model"],
        "openai_correction_models": _string_list(values["openai_correction_models"]),
        "openai_coach_model": values["openai_coach_model"],
        "openai_meeting_model": values["openai_meeting_model"],
        "openai_contact_summary_model": values["openai_contact_summary_model"],
        "openai_decision_model": values["openai_decision_model"],
        "openai_embedding_model": values["openai_embedding_model"],
        "openai_diarization_model": values["openai_diarization_model"],
        "deepseek_base_url": values["deepseek_base_url"],
        "deepseek_configuration_error": values["deepseek_configuration_error"]
        or secret_storage_error(),
        "deepseek_api_key_configured": bool(values["deepseek_api_key"].strip()),
        "deepseek_api_key_hint": mask_api_key(values["deepseek_api_key"]),
        "deepseek_connect_timeout_seconds": int(values["deepseek_connect_timeout_seconds"]),
        "deepseek_read_timeout_seconds": int(values["deepseek_read_timeout_seconds"]),
        "deepseek_asr_model": values["deepseek_asr_model"],
        "deepseek_analysis_model": values["deepseek_analysis_model"],
        "deepseek_assistant_model": values["deepseek_assistant_model"],
        "deepseek_correction_models": _string_list(values["deepseek_correction_models"]),
        "deepseek_coach_model": values["deepseek_coach_model"],
        "deepseek_meeting_model": values["deepseek_meeting_model"],
        "deepseek_contact_summary_model": values["deepseek_contact_summary_model"],
        "deepseek_decision_model": values["deepseek_decision_model"],
        "deepseek_embedding_model": values["deepseek_embedding_model"],
        "deepseek_diarization_model": values["deepseek_diarization_model"],
        "prompt_versions": sorted(available_prompt_versions()),
    }


async def resolve_provider_settings(
    session: AsyncSession,
    *,
    capability: str | None = None,
    provider_override: str | None = None,
    model_override: str | None = None,
    call_tenant: Tenant | None = None,
    defer_correction_validation: bool = False,
) -> Settings:
    """Env settings overlaid with admin platform overrides for provider calls."""
    base = get_settings()
    overrides = await effective_models(session)
    call_mode = overrides["call_asr_mode"]
    call_profile = overrides["call_asr_profile"]
    if call_tenant is not None:
        if call_tenant.call_asr_mode not in {None, "inherit"}:
            call_mode = call_tenant.call_asr_mode
        if call_tenant.call_asr_profile not in {None, "inherit"}:
            call_profile = call_tenant.call_asr_profile
    api_key = normalize_api_key(overrides.get("api_key")) or None
    asr_api_key = normalize_api_key(overrides.get("asr_api_key")) or None
    decision_api_key = normalize_api_key(overrides.get("decision_api_key")) or None
    embedding_api_key = normalize_api_key(overrides.get("embedding_api_key")) or None
    correction_audio_models = _string_list(overrides["correction_audio_models"])
    correction_text_models = _string_list(overrides["correction_text_models"])
    provider_key = "asr_ai_provider" if capability == "asr" else f"{capability}_provider"
    provider = provider_override or overrides.get(provider_key, "aiservice")
    local = capability == "asr" and provider == "local"
    asr_model = overrides["asr_model"]
    if local:
        asr_model = (model_override or "").strip() or asr_model
        validate_local_asr(base, asr_model)
    runtime = base.model_copy(
        update={
            "asr_engine": "tinyasr" if local else "voicesanj",
            "asr_model_name": asr_model,
            "whisper_model": asr_model,
            "voicesanj_asr_model": asr_model,
            "call_asr_mode": call_mode,
            "call_asr_profile": call_profile,
            "call_asr_telephony_threshold": (
                float(overrides["call_asr_telephony_threshold"])
                if overrides["call_asr_telephony_threshold"]
                else None
            ),
            "call_asr_fallback_models": _string_list(overrides["call_asr_fallback_models"]),
            "call_asr_model": overrides["call_asr_model"].strip(),
            "llm_client": "voicesanj",
            "llm_model": overrides["llm_model"],
            "voicesanj_llm_model": overrides["llm_model"],
            "prompt_version": overrides["prompt_version"],
            "audio_preprocessing_enabled": _as_bool(overrides["audio_preprocessing_enabled"]),
            "audio_denoiser_model": overrides["audio_denoiser_model"],
            "audio_enhancement_model": overrides["audio_enhancement_model"],
            "audio_target_loudness_lufs": float(overrides["audio_target_loudness_lufs"]),
            "audio_max_gain_db": float(overrides["audio_max_gain_db"]),
            "analysis_concurrency": int(overrides["analysis_concurrency"]),
            "llm_max_tokens": int(overrides["llm_max_tokens"]),
            "mono_diarization_enabled": _as_bool(overrides["mono_diarization_enabled"]),
            "voice_sentiment_enabled": _as_bool(overrides["voice_sentiment_enabled"]),
            "voice_sentiment_model": overrides["voice_sentiment_model"],
            "voice_sentiment_timeout_seconds": min(
                float(overrides["voice_sentiment_timeout_seconds"]),
                base.voice_sentiment_timeout_seconds,
            ),
            "max_concurrent_emotion_jobs": int(overrides["voice_sentiment_max_concurrent_jobs"]),
            "diarization_model": overrides["diarization_model"],
            "diarization_provider": overrides["diarization_provider"],
            "turn_min_seconds": float(overrides["turn_min_seconds"]),
            "turn_padding_seconds": float(overrides["turn_padding_seconds"]),
            "turn_merge_gap_ms": int(overrides["turn_merge_gap_ms"]),
            # Always replace env keys so only the Settings-panel secret is used.
            "voicesanj_api_key": api_key,
            "voicesanj_base_url": overrides["voicesanj_base_url"],
            "openai_api_key": api_key,
            "asr_provider_base_url": overrides["asr_base_url"],
            "asr_provider_api_key": asr_api_key,
            "decision_api_key": decision_api_key,
            "decision_model": overrides["decision_model"],
            "decision_fallback_model": overrides["decision_fallback_model"],
            "decision_confidence_threshold": float(overrides["decision_confidence_threshold"]),
            "embedding_base_url": overrides["embedding_base_url"],
            "embedding_api_key": embedding_api_key,
            "embedding_model": overrides["embedding_model"],
            "correction_enabled": _as_bool(overrides["correction_enabled"]),
            "correction_mode": overrides["correction_mode"],
            "correction_audio_models": correction_audio_models,
            "correction_text_models": correction_text_models,
            "correction_prompt": overrides["correction_prompt"],
            "correction_strictness": overrides["correction_strictness"],
            "correction_max_uncertain_ratio": float(overrides["correction_max_uncertain_ratio"]),
            "correction_timeout_seconds": int(overrides["correction_timeout_seconds"]),
            "correction_max_retries": int(overrides["correction_max_retries"]),
            "correction_failure_policy": overrides["correction_failure_policy"],
            "aiservice_asr_path": AISERVICE_PATHS["asr"],
            "aiservice_analysis_path": AISERVICE_PATHS["analysis"],
            "aiservice_chat_path": _chat_path(overrides["chat_route"]),
            "aiservice_decision_path": AISERVICE_PATHS["decision"],
            "aiservice_embedding_path": AISERVICE_PATHS["embedding"],
        }
    )
    if capability == "coach":
        runtime = runtime.model_copy(
            update={
                "llm_model": overrides["coach_model"] or runtime.llm_model,
                "voicesanj_llm_model": overrides["coach_model"] or runtime.voicesanj_llm_model,
                "aiservice_chat_path": _chat_path(overrides["coach_route"]),
            }
        )
    if capability == "meeting":
        meeting_model = (model_override or "").strip() or overrides["meeting_model"]
        runtime = runtime.model_copy(
            update={
                "llm_model": meeting_model or runtime.llm_model,
                "voicesanj_llm_model": meeting_model or runtime.voicesanj_llm_model,
                "aiservice_chat_path": _chat_path(overrides["meeting_route"]),
            }
        )
    if capability == "contact_summary":
        summary_model = (model_override or "").strip() or overrides["contact_summary_model"]
        runtime = runtime.model_copy(
            update={
                "llm_model": summary_model or runtime.llm_model,
                "voicesanj_llm_model": summary_model or runtime.voicesanj_llm_model,
                "aiservice_chat_path": _chat_path(overrides["contact_summary_route"]),
            }
        )
    if capability is None:
        return runtime
    if local:
        return runtime.model_copy(
            update={
                "active_ai_provider": "local",
                "call_asr_mode": "legacy",
                "call_asr_model": asr_model,
                "call_asr_fallback_models": [],
                "asr_provider_base_url": "",
                "asr_provider_api_key": None,
            }
        )
    if not is_direct(provider):
        return runtime.model_copy(update={"active_ai_provider": "aiservice"})
    if provider == BIFROST.provider:
        gateway = BIFROST
        prefix = "bifrost"
    elif provider == OPENAI.provider:
        gateway = OPENAI
        prefix = "openai"
    elif provider == DEEPSEEK.provider:
        gateway = DEEPSEEK
        prefix = "deepseek"
    else:
        gateway = NINE_ROUTER
        prefix = "ninerouter"
    if capability == "correction" and defer_correction_validation:
        # Snapshot the route alongside the completed transcript before the correction worker
        # validates credentials and models. A gateway error must not roll back earlier stages.
        return runtime.model_copy(
            update={
                "active_ai_provider": provider,
                "correction_text_models": _string_list(overrides[f"{prefix}_correction_models"]),
            }
        )
    if overrides.get(f"{prefix}_configuration_error"):
        raise ProviderError(
            gateway.configuration_code, overrides[f"{prefix}_configuration_error"], retryable=False
        )
    direct_key = normalize_api_key(overrides.get(f"{prefix}_api_key")) or None
    direct_base = normalize_provider_base_url(overrides[f"{prefix}_base_url"])
    model_key = {
        "asr": f"{prefix}_asr_model",
        "analysis": f"{prefix}_analysis_model",
        "assistant": f"{prefix}_assistant_model",
        "coach": f"{prefix}_coach_model",
        "meeting": f"{prefix}_meeting_model",
        "contact_summary": f"{prefix}_contact_summary_model",
        "decision": f"{prefix}_decision_model",
        "embedding": f"{prefix}_embedding_model",
        # Speaker diarization runs on a gateway only where the operator has chosen a
        # model for it; the local aiservice bundle stays the default.
        "diarization": f"{prefix}_diarization_model",
    }.get(capability)
    direct_model = ""
    if model_key:
        direct_model = (model_override or "").strip() or overrides.get(model_key, "").strip()
    if model_key and not direct_model:
        raise ProviderError(
            f"{prefix}_model_missing",
            f"برای اجرای مستقیم از {gateway.label}، انتخاب مدل الزامی است.",
            retryable=False,
        )
    direct_correction_models = _string_list(overrides[f"{prefix}_correction_models"])
    if capability == "correction" and not direct_correction_models:
        raise ProviderError(
            f"{prefix}_model_missing",
            f"برای اجرای مستقیم از {gateway.label}، انتخاب مدل تصحیح الزامی است.",
            retryable=False,
        )
    updates: dict[str, Any] = {
        "active_ai_provider": provider,
        "analysis_provider": overrides["analysis_provider"],
        "assistant_provider": overrides["assistant_provider"],
        "coach_provider": overrides["coach_provider"],
        "meeting_provider": overrides["meeting_provider"],
        "correction_provider": overrides["correction_provider"],
        "decision_provider": overrides["decision_provider"],
        "embedding_provider": overrides["embedding_provider"],
        f"{prefix}_base_url": direct_base,
        f"{prefix}_api_key": direct_key,
        f"{prefix}_connect_timeout_seconds": float(overrides[f"{prefix}_connect_timeout_seconds"]),
        f"{prefix}_read_timeout_seconds": float(overrides[f"{prefix}_read_timeout_seconds"]),
        "ninerouter_direct_prompt": _direct_prompt(overrides, capability),
    }
    # Only the capability being resolved may touch its own runtime fields. Overwriting the
    # embedding/decision model here used to leak the chat model into unrelated capabilities.
    if capability in {"analysis", "assistant", "coach", "meeting", "correction", "contact_summary"}:
        updates.update(
            {
                "llm_client": gateway.name,
                "llm_model": direct_model or runtime.llm_model,
                "voicesanj_llm_model": direct_model or runtime.voicesanj_llm_model,
                "llama_server_urls": direct_base,
                "openai_api_key": direct_key,
            }
        )
    if capability == "correction" and direct_correction_models:
        updates["correction_text_models"] = direct_correction_models
    if capability == "asr":
        updates.update(
            {
                "asr_engine": "whisper",
                "asr_model_name": direct_model,
                "whisper_model": direct_model,
                "asr_provider_base_url": direct_base,
                "asr_provider_api_key": direct_key,
            }
        )
    if capability == "diarization":
        updates.update(
            {
                "diarization_provider": provider,
                "diarization_model": direct_model or runtime.diarization_model,
                "ninerouter_base_url": (
                    direct_base if gateway is NINE_ROUTER else runtime.ninerouter_base_url
                ),
                "bifrost_base_url": (
                    direct_base if gateway is BIFROST else runtime.bifrost_base_url
                ),
                "openai_base_url": (direct_base if gateway is OPENAI else runtime.openai_base_url),
                "deepseek_base_url": (
                    direct_base if gateway is DEEPSEEK else runtime.deepseek_base_url
                ),
                f"{prefix}_base_url": direct_base,
                f"{prefix}_api_key": direct_key,
            }
        )
    if capability == "decision":
        updates.update({"decision_model": direct_model, "decision_api_key": direct_key})
    if capability == "embedding":
        updates.update(
            {
                "embedding_base_url": direct_base,
                "embedding_api_key": direct_key,
                "embedding_model": direct_model,
            }
        )
    return runtime.model_copy(update=updates)


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


_DIRECT_PROMPT_KEYS = {
    "asr": "ninerouter_direct_asr_prompt",
    "analysis": "ninerouter_direct_analysis_prompt",
    "assistant": "ninerouter_direct_assistant_prompt",
    "coach": "ninerouter_direct_coach_prompt",
    "meeting": "ninerouter_direct_meeting_prompt",
    "contact_summary": "ninerouter_direct_contact_summary_prompt",
    "correction": "ninerouter_direct_correction_prompt",
    "decision": "ninerouter_direct_decision_prompt",
}


def _direct_prompt(overrides: dict[str, str], capability: str | None) -> str:
    """Gateway prompt for the capability; blank when the capability has none.

    The setting keys still carry the ``ninerouter`` name, but the value belongs to the direct
    gateway of the resolved capability, whichever one that is.
    """
    key = _DIRECT_PROMPT_KEYS.get(capability or "")
    return str(overrides.get(key, "")) if key else ""


def _string_list(value: str) -> list[str]:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        parsed = [item.strip() for item in value.split(",")]
    if not isinstance(parsed, list):
        return []
    return [str(item).strip() for item in parsed if str(item).strip()]


def _audio_catalog(models: dict[str, tuple[str, str]]) -> list[dict[str, str]]:
    return [
        {"id": model_id, "label": label, "description": description}
        for model_id, (label, description) in models.items()
    ]
