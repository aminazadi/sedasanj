"""Personal Jalase-Negar flows: one meter, personal-only endpoints and deleting a meeting."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from plan_helpers import make_org, requires_postgres, scratch  # noqa: F401
from sqlalchemy import select, text

from app import db
from app.errors import ApiError
from app.models import (
    AiUsageEvent,
    ApiKey,
    CreditReservation,
    JalaseCreditLedger,
    Meeting,
    MeetingDocument,
    MeetingMinutes,
    MeetingSegment,
    Subscription,
    Tenant,
    TokenGrant,
    User,
)
from app.routers import admin_jalase_customers, jalase_negar_app
from app.routers.meetings import create_session
from app.schemas import MeetingSessionIn
from app.services import commerce, jalase_accounts, jalase_ledger, payments

pytestmark = requires_postgres

TABLES = (
    "jalase_credit_ledger",
    "meeting_documents",
    "meeting_send_cancellations",
    "meeting_segments",
    "meeting_minutes",
    "meetings",
    "credit_reservations",
    "ledger_entries",
    "credit_grants",
    "tenant_balance_cache",
    "api_keys",
    "audit_events",
    "jalase_earned_achievements",
    "jalase_xp_events",
    "token_grants",
    "invoices",
    "order_items",
    "orders",
    "subscriptions",
    "users",
)


@pytest.fixture()
async def created(scratch: None) -> AsyncIterator[list[UUID]]:  # noqa: F811
    tenants: list[UUID] = []
    yield tenants
    async with db.session_scope(staff=True) as session:
        await session.execute(text("SET LOCAL session_replication_role = replica"))
        for tenant_id in tenants:
            for table in TABLES:
                await session.execute(
                    text(f"DELETE FROM {table} WHERE tenant_id = :t"), {"t": tenant_id}
                )
            await session.execute(text("DELETE FROM tenants WHERE id = :t"), {"t": tenant_id})


async def personal(created: list[UUID]) -> tuple[UUID, UUID]:
    async with db.session_scope(staff=True) as session:
        tenant, user = await jalase_accounts.create_personal_account(
            session, mobile="09" + str(uuid4().int)[:9], display_name="سارا", ip="127.0.0.1"
        )
        created.append(tenant.id)
        return tenant.id, user.id


def principal(tenant_id: UUID, user_id: UUID) -> SimpleNamespace:
    return SimpleNamespace(
        tenant_id=tenant_id, user_id=user_id, id=uuid4(), kind="mobile", role="user"
    )


def session_in() -> MeetingSessionIn:
    return MeetingSessionIn(
        client_meeting_id=uuid4(),
        started_at=datetime.now(UTC),
        sample_rate=16000,
        channels=1,
        app_version="1.0.0",
        input_kind="text",
    )


async def test_a_personal_account_needs_tokens_not_minutes(created: list[UUID]) -> None:
    """The app shows hours of tokens; the minute ledger must not block a personal account."""
    tenant_id, user_id = await personal(created)
    async with db.session_scope(tenant_id) as session:
        await session.execute(
            text("UPDATE tenant_balance_cache SET seconds = 0 WHERE tenant_id = :t"),
            {"t": tenant_id},
        )
    async with db.session_scope(tenant_id) as session:
        out = await create_session(
            session_in(), SimpleNamespace(status_code=200), principal(tenant_id, user_id), session
        )
    assert out.status == "receiving"
    async with db.session_scope(tenant_id) as session:
        reservations = (
            await session.execute(
                select(CreditReservation).where(CreditReservation.tenant_id == tenant_id)
            )
        ).scalars()
        assert list(reservations) == []


async def test_an_organization_key_cannot_use_the_personal_endpoints(
    created: list[UUID],
) -> None:
    org = await make_org()
    created.append(org.tenant_id)
    org_principal = principal(org.tenant_id, org.user_id)
    for call in (
        jalase_negar_app.get_progress,
        jalase_negar_app.get_invite,
        jalase_negar_app.get_usage,
        jalase_negar_app.list_plans,
    ):
        with pytest.raises(ApiError) as refused:
            await call(org_principal)  # type: ignore[arg-type]
        assert refused.value.code == "forbidden"


async def test_meeting_catalog_and_transcript_are_scoped_to_the_owner(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    other_tenant, other_user = await personal(created)
    same_time = datetime.now(UTC)
    async with db.session_scope(tenant_id) as session:
        meetings = [
            Meeting(
                tenant_id=tenant_id,
                owner_user_id=user_id,
                client_meeting_id=uuid4(),
                status="complete",
                started_at=same_time,
            )
            for _ in range(2)
        ]
        session.add_all(meetings)
        await session.flush()
        ids = sorted((meeting.id for meeting in meetings), reverse=True)
        session.add_all(
            MeetingSegment(
                tenant_id=tenant_id,
                meeting_id=ids[0],
                t_start_ms=start,
                t_end_ms=start + 100,
                text=line,
            )
            for start, line in [(100, "دوم"), (0, "اول")]
        )

    owner = principal(tenant_id, user_id)
    for page, expected in enumerate(ids, start=1):
        result = await jalase_negar_app.list_my_meetings(owner, page, 1)  # type: ignore[arg-type]
        assert result["total"] == 2
        items = result["items"]
        assert isinstance(items, list)
        assert [row["id"] for row in items] == [str(expected)]
    transcript = await jalase_negar_app.read_meeting_transcript(ids[0], owner)  # type: ignore[arg-type]
    assert transcript["text"] == "اول\nدوم"
    for stranger in (principal(tenant_id, other_user), principal(other_tenant, other_user)):
        with pytest.raises(ApiError) as refused:
            await jalase_negar_app.read_meeting_transcript(ids[0], stranger)  # type: ignore[arg-type]
        assert refused.value.code == "meeting_not_found"


async def test_the_minutes_route_says_whether_the_meeting_is_still_processing(
    created: list[UUID],
) -> None:
    """A minutes tab cannot tell "not built yet" from "never going to be": send the state."""
    tenant_id, user_id = await personal(created)
    async with db.session_scope(tenant_id) as session:
        building = Meeting(
            tenant_id=tenant_id,
            owner_user_id=user_id,
            client_meeting_id=uuid4(),
            status="processing",
            progress_pct=80,
            progress_detail="در حال تهیه صورت‌جلسه",
            started_at=datetime.now(UTC),
        )
        done = Meeting(
            tenant_id=tenant_id,
            owner_user_id=user_id,
            client_meeting_id=uuid4(),
            status="complete",
            progress_pct=100,
            started_at=datetime.now(UTC),
        )
        broken = Meeting(
            tenant_id=tenant_id,
            owner_user_id=user_id,
            client_meeting_id=uuid4(),
            status="failed_terminal",
            error_code="meeting_provider_timeout",
            started_at=datetime.now(UTC),
        )
        session.add_all([building, done, broken])
        await session.flush()
        session.add(
            MeetingMinutes(
                tenant_id=tenant_id,
                meeting_id=done.id,
                version=1,
                content_md="# جلسه\n\n## خلاصه\nمتن",
                structured={"summary": "متن"},
                is_selected=True,
            )
        )
        ids = {"building": building.id, "done": done.id, "broken": broken.id}

    async def read(meeting_id: UUID) -> dict[str, object]:
        return await jalase_negar_app.my_meeting_minutes(  # type: ignore[arg-type]
            meeting_id, principal(tenant_id, user_id)
        )

    building_out = await read(ids["building"])
    assert building_out["processing"] is True
    assert building_out["status"] == "processing"
    assert building_out["progress_pct"] == 80
    assert building_out["progress_detail"] == "در حال تهیه صورت‌جلسه"
    assert building_out["markdown"] is None

    done_out = await read(ids["done"])
    assert done_out["processing"] is False
    assert done_out["markdown"] == "# جلسه\n\n## خلاصه\nمتن"

    # A stopped meeting is not "still processing": the app must not keep polling it.
    broken_out = await read(ids["broken"])
    assert broken_out["processing"] is False
    assert broken_out["error_code"] == "meeting_provider_timeout"


async def test_deleting_a_meeting_removes_it_and_its_documents(created: list[UUID]) -> None:
    tenant_id, user_id = await personal(created)
    async with db.session_scope(tenant_id) as session:
        meeting = Meeting(
            tenant_id=tenant_id,
            owner_user_id=user_id,
            client_meeting_id=uuid4(),
            status="complete",
            started_at=datetime.now(UTC),
        )
        session.add(meeting)
        await session.flush()
        session.add(
            MeetingDocument(
                tenant_id=tenant_id,
                meeting_id=meeting.id,
                output_type_code="minutes",
                output_type_version=1,
                status="done",
            )
        )
        meeting_id = meeting.id
    await jalase_negar_app.delete_my_meeting(
        meeting_id,
        SimpleNamespace(client=None),
        principal(tenant_id, user_id),  # type: ignore[arg-type]
    )
    async with db.session_scope(tenant_id) as session:
        assert await session.get(Meeting, meeting_id) is None
        assert (
            await session.execute(
                select(MeetingDocument).where(MeetingDocument.meeting_id == meeting_id)
            )
        ).first() is None


async def test_delete_by_client_id_wins_even_before_session_creation(created: list[UUID]) -> None:
    tenant_id, user_id = await personal(created)
    actor = principal(tenant_id, user_id)
    payload = session_in()
    response = await jalase_negar_app.delete_my_client_meeting(
        payload.client_meeting_id, SimpleNamespace(client=None), actor
    )
    assert response.status_code == 204
    async with db.session_scope(tenant_id) as session:
        with pytest.raises(ApiError, match="حذف") as exc:
            await create_session(payload, SimpleNamespace(status_code=200), actor, session)
        assert exc.value.code == "meeting_closed"


async def test_a_deleted_account_leaves_no_active_key(created: list[UUID]) -> None:
    tenant_id, user_id = await personal(created)
    async with db.session_scope(tenant_id) as session:
        session.add(
            TokenGrant(
                tenant_id=tenant_id,
                source="purchase",
                total_tokens=500,
                remaining_tokens=500,
            )
        )
        session.add(
            AiUsageEvent(
                tenant_id=tenant_id,
                feature="minutes",
                provider="test",
                usage_source="reported",
                total_tokens=100,
            )
        )
        await session.flush()
        await jalase_ledger.record(
            session,
            tenant_id,
            500,
            source="purchase",
            description="اعتبار آزمایشی برای حذف حساب",
            idempotency_key="delete-account-test",
        )
    await jalase_accounts.delete_account(tenant_id=tenant_id, user_id=user_id)
    async with db.session_scope(tenant_id) as session:
        assert (
            await session.execute(
                select(JalaseCreditLedger).where(JalaseCreditLedger.tenant_id == tenant_id)
            )
        ).first() is None
        assert (
            await session.execute(select(AiUsageEvent).where(AiUsageEvent.tenant_id == tenant_id))
        ).first() is None
    async with db.session_scope(staff=True) as session:
        keys = (
            (await session.execute(select(ApiKey).where(ApiKey.tenant_id == tenant_id)))
            .scalars()
            .all()
        )
        assert all(key.revoked_at is not None for key in keys)
        assert (await session.get(Tenant, tenant_id)).status == "deleted"  # type: ignore[union-attr]
        user = await session.get(User, user_id)
        assert user is not None and user.mobile_number is None


async def test_the_order_list_and_receipt_carry_the_invoice_and_tax(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    buyer = principal(tenant_id, user_id)
    async with db.session_scope(staff=True) as session:
        tenant = await session.get(Tenant, tenant_id)
        user = await session.get(User, user_id)
        assert tenant is not None and user is not None
        order = await commerce.create_subscription_order(
            session,
            tenant=tenant,
            plan_code="jn_bronze",
            period="monthly",
            extra_operators=0,
            customer_name="سارا",
            customer_email=user.email,
            customer_mobile=user.mobile_number or "",
            invoice_profile={},
            idempotency_key=uuid4().hex,
            product="jalase_negar",
        )
        await session.flush()
        order_id = order.id
        amount = order.amount_toman
        await payments.fulfill_order(session, order)

    listing = await jalase_negar_app.list_orders(buyer, offset=0, limit=20)  # type: ignore[arg-type]
    assert listing["total"] == 1
    listed = listing["items"][0]  # type: ignore[index]
    assert (listed["id"], listed["status"], listed["amount_toman"]) == (
        str(order_id),
        "paid",
        amount,
    )
    assert listed["invoice_id"]

    receipt = await jalase_negar_app.order_status(order_id, buyer)  # type: ignore[arg-type]
    assert receipt["status"] == "paid"
    assert receipt["items"] and receipt["items"][0]["kind"] == "subscription"  # type: ignore[index]
    invoice = receipt["invoice"]
    assert isinstance(invoice, dict)
    assert invoice["tax_toman"] == receipt["tax_toman"]
    assert invoice["amount_toman"] == receipt["amount_toman"]

    pdf = await jalase_negar_app.invoice_document(UUID(invoice["id"]), buyer)  # type: ignore[arg-type]
    assert pdf.media_type == "application/pdf"
    assert pdf.body.startswith(b"%PDF")
    assert "no-store" in pdf.headers["cache-control"]

    with pytest.raises(ApiError) as missing:
        await jalase_negar_app.invoice_document(uuid4(), buyer)  # type: ignore[arg-type]
    assert missing.value.code == "not_found"


async def test_the_free_plan_reports_no_end_date(
    created: list[UUID],
) -> None:
    """A new account is on the perpetual free plan, and the app crashed on its sentinel end.

    The row keeps a year-9999 end so no sweep expires it, but the app's Jalali formatter only
    computes Gregorian years 560-3798 and threw while the account card was building.  The API
    must never hand that sentinel to a client: no end date, and a flag saying the plan is
    perpetual so a null date is not read as "no plan".
    """
    tenant_id, user_id = await personal(created)
    buyer = principal(tenant_id, user_id)

    view = await jalase_negar_app.get_subscription(buyer)  # type: ignore[arg-type]
    assert view["plan"]["code"] == "jn_free"
    assert view["period_end"] is None
    assert view["perpetual"] is True
    assert view["days_left"] == 0

    # Every other date the app reads from this router is guarded the same way.
    async with db.session_scope(staff=True) as session:
        period_end = (
            await session.execute(
                select(Subscription.period_end).where(Subscription.tenant_id == tenant_id)
            )
        ).scalar_one()
        assert period_end.year == 9999
    me = await jalase_negar_app.me(buyer)  # type: ignore[arg-type]
    assert me["plan"] is not None
    assert me["plan"]["period_end"] is None


async def test_the_subscription_view_offers_a_manual_monthly_renewal(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    buyer = principal(tenant_id, user_id)
    async with db.session_scope(staff=True) as session:
        tenant = await session.get(Tenant, tenant_id)
        user = await session.get(User, user_id)
        assert tenant is not None and user is not None
        order = await commerce.create_subscription_order(
            session,
            tenant=tenant,
            plan_code="jn_silver",
            period="monthly",
            extra_operators=0,
            customer_name="سارا",
            customer_email=user.email,
            customer_mobile=user.mobile_number or "",
            invoice_profile={},
            idempotency_key=uuid4().hex,
            product="jalase_negar",
        )
        await session.flush()
        await payments.fulfill_order(session, order)

    view = await jalase_negar_app.get_subscription(buyer)  # type: ignore[arg-type]
    assert view["plan"] == {"code": "jn_silver", "name": "جلسه‌نگار نقره‌ای"}
    assert view["status"] == "active"
    assert view["renew_price_toman"] == 480_000
    assert view["monthly_hours"] == 40.0
    days_left = view["days_left"]
    assert isinstance(days_left, int) and 27 <= days_left <= 32
    assert view["can_renew"] is True
    assert view["cancel_at_period_end"] is False


async def test_a_plan_change_is_scheduled_for_the_next_term(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    buyer = principal(tenant_id, user_id)
    async with db.session_scope(staff=True) as session:
        tenant = await session.get(Tenant, tenant_id)
        user = await session.get(User, user_id)
        assert tenant is not None and user is not None
        order = await commerce.create_subscription_order(
            session,
            tenant=tenant,
            plan_code="jn_silver",
            period="monthly",
            extra_operators=0,
            customer_name="سارا",
            customer_email=user.email,
            customer_mobile=user.mobile_number or "",
            invoice_profile={},
            idempotency_key=uuid4().hex,
            product="jalase_negar",
        )
        await session.flush()
        await payments.fulfill_order(session, order)

    scheduled = await jalase_negar_app.schedule_plan_change(  # type: ignore[arg-type]
        jalase_negar_app.SubscriptionChange(plan_code="jn_gold"), buyer
    )
    assert scheduled["status"] == "scheduled"
    assert scheduled["plan"]["code"] == "jn_gold"

    view = await jalase_negar_app.get_subscription(buyer)  # type: ignore[arg-type]
    assert view["plan"]["code"] == "jn_silver"
    assert view["next_plan"]["code"] == "jn_gold"
    assert view["next_plan"]["name"] == "جلسه‌نگار طلایی"
    assert view["cancel_at_period_end"] is False

    with pytest.raises(ApiError) as conflict:
        await jalase_negar_app.schedule_plan_change(  # type: ignore[arg-type]
            jalase_negar_app.SubscriptionChange(plan_code="jn_silver"), buyer
        )
    assert conflict.value.code == "change_conflict"

    await jalase_negar_app.cancel_plan_change(buyer)  # type: ignore[arg-type]
    view = await jalase_negar_app.get_subscription(buyer)  # type: ignore[arg-type]
    assert view["next_plan"] is None


async def test_canceling_stops_the_next_renewal_but_keeps_the_term(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    buyer = principal(tenant_id, user_id)
    async with db.session_scope(staff=True) as session:
        tenant = await session.get(Tenant, tenant_id)
        user = await session.get(User, user_id)
        assert tenant is not None and user is not None
        order = await commerce.create_subscription_order(
            session,
            tenant=tenant,
            plan_code="jn_bronze",
            period="monthly",
            extra_operators=0,
            customer_name="سارا",
            customer_email=user.email,
            customer_mobile=user.mobile_number or "",
            invoice_profile={},
            idempotency_key=uuid4().hex,
            product="jalase_negar",
        )
        await session.flush()
        await payments.fulfill_order(session, order)

    stopped = await jalase_negar_app.cancel_subscription(buyer)  # type: ignore[arg-type]
    assert stopped["cancel_at_period_end"] is True
    view = await jalase_negar_app.get_subscription(buyer)  # type: ignore[arg-type]
    assert view["status"] == "active"
    assert view["cancel_at_period_end"] is True
    assert view["period_end"] is not None

    resumed = await jalase_negar_app.resume_subscription(buyer)  # type: ignore[arg-type]
    assert resumed["cancel_at_period_end"] is False
    view = await jalase_negar_app.get_subscription(buyer)  # type: ignore[arg-type]
    assert view["cancel_at_period_end"] is False


async def test_staff_see_a_personal_account_with_its_plan_and_orders(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    async with db.session_scope(staff=True) as session:
        tenant = await session.get(Tenant, tenant_id)
        user = await session.get(User, user_id)
        assert tenant is not None and user is not None
        order = await commerce.create_subscription_order(
            session,
            tenant=tenant,
            plan_code="jn_bronze",
            period="monthly",
            extra_operators=0,
            customer_name="سارا",
            customer_email=user.email,
            customer_mobile=user.mobile_number or "",
            invoice_profile={},
            idempotency_key=uuid4().hex,
            product="jalase_negar",
        )
        await session.flush()
        await payments.fulfill_order(session, order)

    async with db.session_scope(staff=True) as session:
        listing = await admin_jalase_customers.list_customers(
            None,
            session,
            q="سارا",
            offset=0,
            limit=25,  # type: ignore[arg-type]
        )
        detail = await admin_jalase_customers.customer_detail(
            tenant_id,
            None,
            session,  # type: ignore[arg-type]
        )

    assert listing["total"] == 1
    assert listing["items"][0]["tenant_id"] == str(tenant_id)
    assert detail["subscription"]["plan_code"] == "jn_bronze"
    assert detail["usage"]["plan_hours"] == 20.0
    assert detail["orders"][0]["status"] == "paid"
    assert detail["orders"][0]["invoice_id"]
    assert detail["history"]["days"] == 30


async def test_credit_grants_list_open_topups(created: list[UUID]) -> None:
    tenant_id, user_id = await personal(created)
    buyer = principal(tenant_id, user_id)
    async with db.session_scope(tenant_id) as session:
        session.add(
            TokenGrant(
                tenant_id=tenant_id,
                source="purchase",
                total_tokens=1_000,
                remaining_tokens=600,
            )
        )
        session.add(
            TokenGrant(
                tenant_id=tenant_id,
                source="reward",
                total_tokens=500,
                remaining_tokens=0,
            )
        )

    listing = await jalase_negar_app.credit_grants(buyer)  # type: ignore[arg-type]
    assert listing["total_remaining_tokens"] == 600
    assert len(listing["items"]) == 1  # type: ignore[arg-type]
    assert listing["items"][0]["source"] == "purchase"  # type: ignore[index]


async def test_credit_ledger_appends_once_and_follows_the_grants(created: list[UUID]) -> None:
    tenant_id, user_id = await personal(created)
    buyer = principal(tenant_id, user_id)
    async with db.session_scope(tenant_id) as session:
        session.add(
            TokenGrant(
                tenant_id=tenant_id,
                source="purchase",
                total_tokens=1_000,
                remaining_tokens=1_000,
            )
        )
        await jalase_ledger.record(
            session,
            tenant_id,
            1_000,
            source="purchase",
            description="خرید ۱٬۰۰۰ توکن",
            idempotency_key="token-purchase:test",
        )
    # A retried write with the same key must not append a second movement.
    async with db.session_scope(tenant_id) as session:
        await jalase_ledger.record(
            session,
            tenant_id,
            1_000,
            source="purchase",
            description="خرید ۱٬۰۰۰ توکن",
            idempotency_key="token-purchase:test",
        )

    listing = await jalase_negar_app.credit_ledger(  # type: ignore[arg-type]
        buyer, limit=50, offset=0
    )
    assert listing["total"] == 1
    assert listing["balance_tokens"] == 1_000
    assert listing["items"][0]["delta_tokens"] == 1_000  # type: ignore[index]
    assert listing["items"][0]["balance_after"] == 1_000  # type: ignore[index]

    # Spending the extra credit moves the balance and leaves a negative row.
    async with db.session_scope(tenant_id) as session:
        stored = await session.scalar(select(TokenGrant).where(TokenGrant.tenant_id == tenant_id))
        assert stored is not None
        stored.remaining_tokens = 400
        await jalase_ledger.record(
            session,
            tenant_id,
            -600,
            source="usage",
            description="مصرف پردازش هوش مصنوعی از اعتبار اضافه",
        )

    listing = await jalase_negar_app.credit_ledger(  # type: ignore[arg-type]
        buyer, limit=50, offset=0
    )
    assert listing["total"] == 2
    assert listing["balance_tokens"] == 400
    assert listing["items"][0]["delta_tokens"] == -600  # type: ignore[index]
    assert listing["items"][0]["balance_after"] == 400  # type: ignore[index]


async def test_payment_methods_can_be_listed_before_an_amount_is_known(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    buyer = principal(tenant_id, user_id)

    # The app asks this before it has built the order, so the amount is optional.
    methods = await jalase_negar_app.payment_methods(buyer, None)  # type: ignore[arg-type]
    assert isinstance(methods, list)
    for method in methods:
        assert set(method) == {
            "code",
            "name",
            "description",
            "min_toman",
            "max_toman",
            "available",
            "sandbox",
        }


async def test_the_document_library_lists_documents_with_their_meeting(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    async with db.session_scope(tenant_id) as session:
        meeting = await create_session(
            session_in(),
            SimpleNamespace(status_code=200),
            principal(tenant_id, user_id),
            session,
        )
        session.add(
            MeetingDocument(
                tenant_id=tenant_id,
                meeting_id=meeting.meeting_id,
                output_type_code="minutes",
                output_type_version=1,
                status="done",
            )
        )
        await session.commit()

    page = await jalase_negar_app.list_all_documents(principal(tenant_id, user_id), None, 0, 30)
    assert page["total"] == 1
    item = page["items"][0]
    assert item["meeting_id"] == str(meeting.meeting_id)
    assert "meeting_title" in item
    assert item["output_type"] == "minutes"


async def test_sessions_list_the_phone_in_hand_and_revoke_another(
    created: list[UUID],
) -> None:
    tenant_id, user_id = await personal(created)
    async with db.session_scope(staff=True) as session:
        current = ApiKey(
            tenant_id=tenant_id,
            user_id=user_id,
            kind="mobile",
            key_hash="first-phone",
            key_prefix="jn_first",
            label="این گوشی",
            scopes=["meetings:write"],
        )
        session.add(current)
        other = ApiKey(
            tenant_id=tenant_id,
            user_id=user_id,
            kind="mobile",
            key_hash="second-phone",
            key_prefix="jn_second",
            label="گوشی دوم",
            scopes=["meetings:write"],
        )
        session.add(other)
        await session.commit()
        current_id, other_id = current.id, other.id
    me = SimpleNamespace(
        tenant_id=tenant_id, user_id=user_id, id=current_id, kind="mobile", role="user"
    )
    listing = await jalase_negar_app.list_sessions(me)  # type: ignore[arg-type]
    by_id = {item["id"]: item for item in listing["items"]}
    assert by_id[str(current_id)]["current"] is True
    assert by_id[str(other_id)]["current"] is False
    assert by_id[str(other_id)]["label"] == "گوشی دوم"

    await jalase_negar_app.revoke_session(other_id, me)  # type: ignore[arg-type]
    after = await jalase_negar_app.list_sessions(me)  # type: ignore[arg-type]
    assert [item["id"] for item in after["items"]] == [str(current_id)]

    with pytest.raises(ApiError) as unknown:
        await jalase_negar_app.revoke_session(uuid4(), me)  # type: ignore[arg-type]
    assert unknown.value.code == "not_found"
