"""Atomic webhook delivery claim: one in-flight attempt per webhook, event and call."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from plan_helpers import drop_org, make_org, requires_postgres, scratch
from sqlalchemy import text

from app import db
from app.services import webhook_delivery
from worker_notify import main as notify

__all__ = ["scratch"]


async def _hook(tenant_id: UUID) -> UUID:
    from app.models import Webhook

    hook_id = uuid4()
    async with db.session_scope(tenant_id) as session:
        session.add(
            Webhook(
                id=hook_id,
                tenant_id=tenant_id,
                url="https://hooks.example.test/in",
                secret="current-secret-value",
                events=["call.complete"],
                active=True,
            )
        )
    return hook_id


async def _call(tenant_id: UUID) -> UUID:
    from app.models import Call

    call_id = uuid4()
    now = datetime.now(UTC)
    async with db.session_scope(tenant_id) as session:
        session.add(
            Call(
                id=call_id,
                tenant_id=tenant_id,
                asterisk_uniqueid=f"t-{call_id.hex[:12]}",
                started_at=now,
                ended_at=now,
                duration_ms=1000,
                status="complete",
            )
        )
    return call_id


async def _claim(tenant_id: UUID, hook_id: UUID, call_id: UUID) -> UUID | None:
    return await notify._claim_delivery(
        tenant_id, hook_id, call_id, "call.complete", {"event": "call.complete"}, 1
    )


async def _drop(tenant_id: UUID) -> None:
    async with db.session_scope(tenant_id) as session:
        await session.execute(
            text("DELETE FROM webhook_deliveries WHERE tenant_id = :t"), {"t": tenant_id}
        )
        await session.execute(text("DELETE FROM webhooks WHERE tenant_id = :t"), {"t": tenant_id})


@requires_postgres
async def test_one_in_flight_claim_and_failure_reopens_it(scratch: None) -> None:
    org = await make_org()
    try:
        hook_id = await _hook(org.tenant_id)
        call_id = await _call(org.tenant_id)

        first = await _claim(org.tenant_id, hook_id, call_id)
        assert first is not None
        assert await _claim(org.tenant_id, hook_id, call_id) is None

        await notify._finish_delivery(
            org.tenant_id, first, webhook_delivery.DeliveryResult(500, "HTTP 500", 12), None
        )
        retry = await _claim(org.tenant_id, hook_id, call_id)
        assert retry is not None and retry != first
    finally:
        await _drop(org.tenant_id)
        await drop_org(org)


@requires_postgres
async def test_accepted_delivery_is_never_claimed_again(scratch: None) -> None:
    org = await make_org()
    try:
        hook_id = await _hook(org.tenant_id)
        call_id = await _call(org.tenant_id)

        claimed = await _claim(org.tenant_id, hook_id, call_id)
        assert claimed is not None
        await notify._finish_delivery(
            org.tenant_id, claimed, webhook_delivery.DeliveryResult(200, None, 8), None
        )
        assert await _claim(org.tenant_id, hook_id, call_id) is None
    finally:
        await _drop(org.tenant_id)
        await drop_org(org)


@requires_postgres
async def test_stale_claim_is_released_to_the_next_attempt(scratch: None) -> None:
    org = await make_org()
    try:
        hook_id = await _hook(org.tenant_id)
        call_id = await _call(org.tenant_id)

        stale = await _claim(org.tenant_id, hook_id, call_id)
        assert stale is not None
        async with db.session_scope(org.tenant_id) as session:
            await session.execute(
                text(
                    "UPDATE webhook_deliveries SET created_at = now() - interval '10 minutes' "
                    "WHERE id = :id"
                ),
                {"id": stale},
            )

        assert await _claim(org.tenant_id, hook_id, call_id) is not None
        async with db.session_scope(org.tenant_id) as session:
            error = (
                await session.execute(
                    text("SELECT error FROM webhook_deliveries WHERE id = :id"), {"id": stale}
                )
            ).scalar_one()
        assert error == "stale claim released"
    finally:
        await _drop(org.tenant_id)
        await drop_org(org)
