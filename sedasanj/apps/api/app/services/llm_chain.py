"""Execution chains: one primary provider per capability plus optional fallbacks.

A chain is stored in ``platform_settings`` as JSON text under ``<capability>_chain``:

    [{"provider": "ninerouter_direct", "model": "Claude-free-opencode"},
     {"provider": "bifrost_direct", "model": "openai/gpt-4o-mini"}]

When the key is absent (or unparsable) the chain degrades to the single provider the
capability already selects, so existing installations keep working unchanged.
"""

from __future__ import annotations

import json
import time
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from app.services.ai_gateways import BIFROST, DEEPSEEK, NINE_ROUTER, OPENAI, is_direct
from app.services.provider_errors import ProviderError

MAX_STEPS = 3

# capability -> settings suffix used for the gateway model key
DIRECT_MODEL_KEYS = {
    "asr": "asr_model",
    "analysis": "analysis_model",
    "assistant": "assistant_model",
    "coach": "coach_model",
    "meeting": "meeting_model",
    "contact_summary": "contact_summary_model",
    "correction": "correction_models",
    "decision": "decision_model",
    "embedding": "embedding_model",
}

PROVIDERS = (
    "aiservice",
    NINE_ROUTER.provider,
    BIFROST.provider,
    OPENAI.provider,
    DEEPSEEK.provider,
)

# Capabilities whose chain the workers actually enforce. The streaming and single-shot
# capabilities (assistant, coach, meeting, correction, decision) still run one provider, so a
# chain there would be a silent no-op; they stay out until their call sites learn to fail over.
# Embedding is excluded on purpose: vectors from two different models are not comparable.
CHAIN_CAPABILITIES = ("asr", "analysis", "contact_summary")
CHAIN_KEYS = tuple(f"{capability}_chain" for capability in CHAIN_CAPABILITIES)

# Persian names used in operator-facing messages.
CAPABILITY_LABELS = {
    "asr": "تبدیل صوت",
    "analysis": "تحلیل مکالمات",
    "assistant": "دستیار سازمانی",
    "coach": "مربی",
    "meeting": "صورت‌جلسه",
    "contact_summary": "خلاصهٔ مخاطب تماس ورودی",
    "correction": "تصحیح متن",
    "decision": "تصمیم‌گیری",
    "embedding": "Embedding",
}

# Codes that mean the request itself was wrong: another provider would reject it too.
NON_FALLBACK_CODES = frozenset({"invalid_request"})


@dataclass(frozen=True)
class ChainStep:
    provider: str
    model: str = ""

    @property
    def mode(self) -> str:
        """``sync`` for gateways, ``durable`` for the local engine's queue."""
        return "sync" if self.provider == "local" or is_direct(self.provider) else "durable"

    @property
    def label(self) -> str:
        if self.provider == "local":
            return "اجرای محلی"
        if self.provider == BIFROST.provider:
            return BIFROST.label
        if self.provider == OPENAI.provider:
            return OPENAI.label
        if self.provider == DEEPSEEK.provider:
            return DEEPSEEK.label
        if self.provider == NINE_ROUTER.provider:
            return NINE_ROUTER.label
        return "AISERVICE"

    def as_dict(self) -> dict[str, str]:
        return {"provider": self.provider, "model": self.model, "mode": self.mode}


class ChainExhausted(ProviderError):
    """Every step of a capability chain failed."""

    def __init__(self, capability: str, attempts: list[dict[str, Any]]) -> None:
        last = attempts[-1] if attempts else {}
        detail = str(last.get("detail") or "سرویس‌های هوش مصنوعی پاسخ ندادند.")
        tried = "، ".join(str(item.get("label") or item.get("provider")) for item in attempts)
        name = CAPABILITY_LABELS.get(capability, capability)
        super().__init__(
            "llm_chain_exhausted",
            f"هیچ‌یک از مسیرهای «{name}» پاسخ نداد ({tried}). آخرین خطا: {detail}",
            retryable=True,
        )
        self.attempts = attempts


def parse_chain(raw: Any) -> list[ChainStep]:
    """Parse a stored chain, dropping unknown providers and duplicate steps."""
    if not raw:
        return []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return []
    if not isinstance(raw, list):
        return []
    steps: list[ChainStep] = []
    seen: set[tuple[str, str]] = set()
    for item in raw:
        provider = model = ""
        if isinstance(item, dict):
            provider = str(item.get("provider") or "").strip()
            model = str(item.get("model") or "").strip()
        elif isinstance(item, str):
            provider = item.strip()
        if provider not in PROVIDERS:
            continue
        key = (provider, model)
        if key in seen:
            continue
        seen.add(key)
        steps.append(ChainStep(provider=provider, model=model))
        if len(steps) >= MAX_STEPS:
            break
    return steps


def _provider_of(values: Mapping[str, Any], capability: str) -> str:
    key = "asr_ai_provider" if capability == "asr" else f"{capability}_provider"
    provider = str(values.get(key) or "aiservice").strip()
    return provider if provider in PROVIDERS else "aiservice"


def _first_model(value: Any) -> str:
    """``correction_models`` is a JSON list; take the first entry."""
    if isinstance(value, list):
        return str(value[0]).strip() if value else ""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        parsed = json.loads(text)
    except ValueError:
        return text
    if isinstance(parsed, list):
        return str(parsed[0]).strip() if parsed else ""
    return text


def _direct_model(values: Mapping[str, Any], provider: str, capability: str) -> str:
    suffix = DIRECT_MODEL_KEYS.get(capability, "model")
    prefix = (
        "bifrost"
        if provider == BIFROST.provider
        else "openai"
        if provider == OPENAI.provider
        else "deepseek"
        if provider == DEEPSEEK.provider
        else "ninerouter"
    )
    return _first_model(values.get(f"{prefix}_{suffix}"))


def fallback_step(values: Mapping[str, Any], capability: str) -> ChainStep:
    """The single step implied by the capability's provider selection."""
    provider = _provider_of(values, capability)
    if not is_direct(provider):
        return ChainStep(provider="aiservice")
    return ChainStep(provider=provider, model=_direct_model(values, provider, capability))


def capability_chain(values: Mapping[str, Any], capability: str) -> list[ChainStep]:
    """Stored chain, or the implicit single-provider chain when none is configured."""
    if capability == "asr" and values.get("asr_ai_provider") == "local":
        # Never send local recordings to a previously saved remote fallback.
        return [ChainStep("local", values["asr_model"])]
    steps = parse_chain(values.get(f"{capability}_chain"))
    if steps:
        return steps
    return [fallback_step(values, capability)]


def should_fallback(exc: BaseException) -> bool:
    """Decide whether the next step of the chain should be tried.

    Authentication, network, quota, timeout, missing model and unusable answers move on.
    A rejected request (400/422) or a cancelled run does not: retrying another provider
    would either fail the same way or waste the tenant's budget.
    A truncated answer (finish_reason=length) DOES move on: a different provider may have
    a larger output budget, and the retry-with-doubled-tokens path is not always available.
    """
    if isinstance(exc, TimeoutError):
        return True
    if isinstance(exc, ChainExhausted):
        return False
    if getattr(exc, "stop_reason", None) == "content_filter":
        return False
    if isinstance(exc, ProviderError):
        return exc.code not in NON_FALLBACK_CODES
    if isinstance(exc, (ConnectionError, OSError)):
        return True
    # Invalid JSON after the repair attempt and similar content failures.
    return "json invalid" in str(exc).lower()


def deadline_after(timeout_seconds: float, *, now: float | None = None) -> float:
    """Absolute monotonic deadline, reserving a minute for failure bookkeeping."""
    start = time.monotonic() if now is None else now
    return start + max(float(timeout_seconds) - 60.0, 30.0)


def step_budget(deadline: float, remaining_steps: int, *, now: float | None = None) -> float:
    """Split what is left of the deadline across the steps that are still untried."""
    current = time.monotonic() if now is None else now
    left = deadline - current
    if left <= 0:
        raise TimeoutError("مهلت اجرای تحلیل تمام شد؛ مسیرهای باقی‌مانده اجرا نشدند.")
    return max(left / max(remaining_steps, 1), 5.0)


def ordered_steps(
    values: Mapping[str, Any], capability: str, *, resume_from: str | None = None
) -> list[ChainStep]:
    """Chain steps, restarted at ``resume_from`` when a previous run was pinned to it."""
    steps = capability_chain(values, capability)
    if not resume_from:
        return steps
    for index, step in enumerate(steps):
        if step.provider == resume_from:
            return steps[index:]
    return steps
