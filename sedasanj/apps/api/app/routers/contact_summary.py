"""AI summary of a caller's history for the incoming-call dialog."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.deps import OperatorDep, TenantSession
from app.errors import ApiError
from app.services import contact_summary

router = APIRouter(tags=["contact summary"])


class ContactSummaryIn(BaseModel):
    phone: str = Field(min_length=3, max_length=40)


class ContactSummaryOut(BaseModel):
    summary: str


@router.post("/v1/contacts/summary", response_model=ContactSummaryOut)
async def summarize_contact(
    payload: ContactSummaryIn,
    principal: OperatorDep,
    session: TenantSession,
) -> ContactSummaryOut:
    assert principal.tenant_id is not None
    try:
        summary = await contact_summary.generate(
            principal.tenant_id, payload.phone, principal.id
        )
    except ApiError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ApiError("contact_summary_failed", "تولید خلاصهٔ مخاطب با خطا مواجه شد") from exc
    return ContactSummaryOut(summary=summary)
