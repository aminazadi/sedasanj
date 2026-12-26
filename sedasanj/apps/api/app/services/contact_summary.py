"""AI summary of a caller's history, shown in the incoming-call dialog."""

from __future__ import annotations

import logging
from uuid import UUID

from sqlalchemy import or_, select

from app.db import session_scope
from app.errors import ApiError
from app.models import Call, CallInsight, Contact, CrmOutcome, User
from app.services import tenant_ai_instructions
from app.services.ai_usage import set_ai_feature
from app.services.contacts import phone_key
from app.services.llm_chain import capability_chain, should_fallback
from app.services.organization_memory import append_untrusted_context
from app.services.platform import (
    effective_contact_summary_prompt,
    effective_models,
    resolve_provider_settings,
)
from worker_llm.client import build_client

logger = logging.getLogger(__name__)

HISTORY_LIMIT_DEFAULT = 20
CONTEXT_CHAR_LIMIT = 12_000


def _format_call(call: Call, insight: CallInsight | None, crm: CrmOutcome | None) -> str:
    when = call.started_at.strftime("%Y-%m-%d %H:%M") if call.started_at else "—"
    duration = f"{call.duration_ms // 1000}s" if call.duration_ms else "—"
    lines = [f"- {when} | جهت: {call.direction or '—'} | مدت: {duration} | نوع: {call.call_type}"]
    if insight is not None:
        if insight.summary:
            lines.append(f"  خلاصه: {insight.summary}")
        if insight.intent:
            lines.append(f"  نیت: {insight.intent}")
        if insight.sentiment:
            lines.append(f"  احساس: {insight.sentiment}")
        if insight.action_items:
            items = insight.action_items
            if isinstance(items, list):
                for item in items[:5]:
                    lines.append(f"  اقدام: {item}")
    if crm is not None:
        lines.append(f"  CRM: {crm.outcome} (مرحله: {crm.funnel_stage})")
    return "\n".join(lines)


async def generate(
    tenant_id: UUID,
    caller_number: str,
    user_id: UUID | None = None,
    *,
    operator_id: UUID | None = None,
    principal_id: UUID | None = None,
    user: User | None = None,
    operator_instructions: str | None = None,
    operator_prompt: str | None = None,
    **kwargs: object,
) -> str:
    # Accept a few common aliases so callers/tests can pass the acting operator
    # under whichever name they prefer.
    if user_id is None:
        for candidate in (operator_id, principal_id):
            if candidate is not None:
                user_id = candidate
                break
    if user_id is None:
        for alias in ("operator_user_id", "principal", "actor_id", "actor"):
            value = kwargs.get(alias)
            if isinstance(value, UUID):
                user_id = value
                break
    if operator_instructions is None:
        operator_instructions = operator_prompt
    key = phone_key(caller_number)
    if key is None:
        raise ApiError("invalid_phone", "شمارهٔ تماس‌گیرنده معتبر نیست")

    async with session_scope(tenant_id) as session:
        models = await effective_models(session)
        enabled = str(models.get("contact_summary_enabled", "true")).strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        if not enabled:
            raise ApiError(
                "contact_summary_disabled",
                "خلاصهٔ مخاطب تماس غیرفعال است؛ از تنظیمات پلتفرم آن را فعال کنید",
            )
        history_limit = int(models.get("contact_summary_history_limit", HISTORY_LIMIT_DEFAULT))
        if history_limit < 1:
            history_limit = HISTORY_LIMIT_DEFAULT

        contact = (
            await session.execute(
                select(Contact).where(Contact.tenant_id == tenant_id, Contact.phone_number == key)
            )
        ).scalar_one_or_none()

        calls = (
            (
                await session.execute(
                    select(Call)
                    .where(
                        Call.tenant_id == tenant_id,
                        or_(Call.caller_number == key, Call.dialed_number == key),
                    )
                    .order_by(Call.started_at.desc())
                    .limit(history_limit)
                )
            )
            .scalars()
            .all()
        )

        # Assemble insights and crm outcomes.
        call_ids = [c.id for c in calls]
        insights: dict[UUID, CallInsight] = {}
        if call_ids:
            for insight in (
                (
                    await session.execute(
                        select(CallInsight).where(CallInsight.call_id.in_(call_ids))
                    )
                )
                .scalars()
                .all()
            ):
                insights[insight.call_id] = insight

        crm_by_call: dict[UUID, CrmOutcome] = {}
        if call_ids and models.get("contact_summary_include_crm", "true").lower() == "true":
            for outcome in (
                (await session.execute(select(CrmOutcome).where(CrmOutcome.call_id.in_(call_ids))))
                .scalars()
                .all()
            ):
                if outcome.call_id is not None:
                    crm_by_call[outcome.call_id] = outcome

        base_prompt = await effective_contact_summary_prompt(session)
        org_instructions = await tenant_ai_instructions.get(session, tenant_id, "contact_summary")
        # Operator-level instructions take precedence over organization-level ones.
        resolved_operator_instructions = operator_instructions
        if resolved_operator_instructions is None and user is not None:
            resolved_operator_instructions = user.profile_context
        if resolved_operator_instructions is None and user_id is not None:
            db_user = await session.get(User, user_id)
            if db_user is not None and db_user.tenant_id == tenant_id:
                resolved_operator_instructions = db_user.profile_context
        if (
            resolved_operator_instructions is not None
            and str(resolved_operator_instructions).strip()
        ):
            instructions = str(resolved_operator_instructions).strip()
        else:
            instructions = org_instructions
        context_limit = int(models.get("contact_summary_context_chars", CONTEXT_CHAR_LIMIT))

        # Build caller context.
        parts: list[str] = [f"شمارهٔ تماس‌گیرنده: {key}"]
        if contact is not None:
            parts.append(f"نام: {contact.name}")
            if contact.company:
                parts.append(f"شرکت: {contact.company}")
            if (
                contact.notes
                and models.get("contact_summary_include_notes", "true").lower() == "true"
            ):
                parts.append(f"یادداشت‌های مخاطب: {contact.notes}")
        else:
            parts.append("نام مخاطب در دفتر تلفن یافت نشد.")

        if calls:
            parts.append("تاریخچهٔ تماس‌ها (جدیدترین اول):")
            for call in calls:
                call_insight = insights.get(call.id)
                crm = crm_by_call.get(call.id)
                parts.append(_format_call(call, call_insight, crm))
        else:
            parts.append("هیچ تماس قبلی برای این شماره یافت نشد.")

        user_message = "\n".join(parts)
        if len(user_message) > context_limit:
            marker = "\n…(کوتاه‌شده)"
            user_message = user_message[: context_limit - len(marker)] + marker

        output_contract = (
            "## OUTPUT CONTRACT (fixed by the platform; not editable)\n"
            "فقط متن خلاصهٔ فارسی را برگردان (۳ تا ۶ جمله). بدون JSON، بدون عنوان اضافه، "
            "بدون Markdown. اگر تاریخچه نیست، فقط بنویس «تاریخچهٔ قبلی برای این شماره یافت نشد.»"
        )
        system = tenant_ai_instructions.compose_system_prompt(
            base_prompt, output_contract, instructions
        )
        system = append_untrusted_context(system, user_message, "caller_history")

        set_ai_feature("contact_summary")
        steps = capability_chain(models, "contact_summary")
        for index, step in enumerate(steps):
            try:
                runtime = await resolve_provider_settings(
                    session,
                    capability="contact_summary",
                    provider_override=step.provider,
                    model_override=step.model or None,
                )
                client = build_client(
                    runtime, request_namespace=f"contact_summary:{tenant_id}", purpose="chat"
                )
                try:
                    result = await client.complete(
                        system,
                        "بر اساس داده‌های بالا، خلاصهٔ مخاطب تماس ورودی را تولید کن.",
                        json_object=False,
                    )
                finally:
                    await client.close()
                if result and str(result).strip():
                    return str(result).strip()
            except Exception as exc:
                if index == len(steps) - 1 or not should_fallback(exc):
                    raise
        raise ApiError("contact_summary_failed", "خلاصه‌ای دریافت نشد؛ مسیر مدل را بررسی کنید.")
