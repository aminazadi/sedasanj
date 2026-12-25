from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    FetchedValue,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, CITEXT, INET, JSONB, REAL, TSVECTOR
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import UserDefinedType

TSTZ = DateTime(timezone=True)

CALL_STATUSES = (
    "received",
    "reserved",
    "stored",
    "transcribing",
    "transcribed",
    "correcting",
    "emotion_queued",
    "emotion_analyzing",
    "analyzing",
    "analyzed",
    "billed",
    "notified",
    "complete",
    "no_speech",
    "failed_retryable",
    "failed_terminal",
    "canceled",
    "missed",
)

CALL_TYPES = ("answered", "no_answer", "busy", "congestion", "failed", "canceled", "voicemail")
UNANSWERED_CALL_TYPES = ("no_answer", "busy", "congestion", "failed", "canceled")


class Base(DeclarativeBase):
    pass


class VectorType(UserDefinedType[Any]):
    cache_ok = True

    def get_col_spec(self, **kw: Any) -> str:
        return "vector"


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'active'"))
    timezone: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'Asia/Tehran'")
    )
    locale: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'fa'"))
    price_per_minute_toman: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_minute_quota: Mapped[int | None] = mapped_column(Integer)
    max_concurrent_jobs: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("10")
    )
    audio_retention_days: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("30")
    )
    max_operators: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("5"))
    call_asr_mode: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'inherit'")
    )
    call_asr_profile: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'inherit'")
    )
    pbx_host_uuid: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    operator_ranking_visible: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    # Which product the customer signed up for; plans and listings are kept apart by it.
    product: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'sedasanj'")
    )
    signup_channel: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("product IN ('sedasanj','jalase_negar')", name="tenants_product_check"),
        CheckConstraint(
            "status IN ('pending','provisioning','active','maintenance_readonly',"
            "'migration_failed','suspended','deleted')",
            name="tenants_status_check",
        ),
        CheckConstraint("max_operators >= 0", name="tenants_max_operators_check"),
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    email: Mapped[str] = mapped_column(CITEXT, nullable=False)
    identity_product: Mapped[str] = mapped_column(String(32), server_default=FetchedValue())
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    totp_secret: Mapped[str | None] = mapped_column(Text)
    totp_pending_secret: Mapped[str | None] = mapped_column(Text)
    mobile_number: Mapped[str | None] = mapped_column(Text)
    extension: Mapped[str | None] = mapped_column(Text)
    display_name: Mapped[str | None] = mapped_column(Text)
    profile_context: Mapped[str | None] = mapped_column(Text)
    panel_permissions: Mapped[list[str] | None] = mapped_column(JSONB(none_as_null=True))
    is_primary_admin: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    signup_channel: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "email", name="users_tenant_email_key"),
        CheckConstraint("role IN ('org_admin','operator','viewer')", name="users_role_check"),
        CheckConstraint(
            "NOT is_primary_admin OR (role = 'org_admin' AND panel_permissions IS NULL)",
            name="users_primary_admin_access",
        ),
        Index(
            "users_primary_admin_key",
            "tenant_id",
            unique=True,
            postgresql_where=text("is_primary_admin"),
        ),
        Index(
            "users_tenant_extension_key",
            "tenant_id",
            "extension",
            unique=True,
            postgresql_where=text("extension IS NOT NULL AND btrim(extension) <> ''"),
        ),
        Index(
            "users_tenant_mobile_key",
            "tenant_id",
            "mobile_number",
            unique=True,
            postgresql_where=text("mobile_number IS NOT NULL AND btrim(mobile_number) <> ''"),
        ),
    )


class StaffUser(Base):
    __tablename__ = "staff_users"

    totp_secret: Mapped[str | None] = mapped_column(Text)
    totp_pending_secret: Mapped[str | None] = mapped_column(Text)

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(CITEXT, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    disabled_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("role IN ('super_admin','support')", name="staff_users_role_check"),
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class StaffRefreshToken(Base):
    __tablename__ = "staff_refresh_tokens"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    staff_user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class ApiKey(Base):
    __tablename__ = "api_keys"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    key_hash: Mapped[str] = mapped_column(Text, nullable=False)
    key_prefix: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str | None] = mapped_column(Text)
    archive_format: Mapped[str] = mapped_column(Text, nullable=False, default="gzip")
    archive_password_hash: Mapped[str | None] = mapped_column(Text)
    scopes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(TSTZ)
    allowed_cidrs: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )
    last_used_ip: Mapped[str | None] = mapped_column(INET)
    last_used_at: Mapped[datetime | None] = mapped_column(TSTZ)
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    # Personal mobile-app tokens belong to one user; integration keys have no user.
    user_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'integration'"))

    __table_args__ = (
        CheckConstraint(
            "archive_format IN ('wav','gzip','zip')", name="api_keys_archive_format_check"
        ),
        CheckConstraint("cardinality(scopes) > 0", name="api_keys_scopes_not_empty"),
        CheckConstraint("kind IN ('integration','mobile')", name="api_keys_kind_check"),
        CheckConstraint(
            "kind <> 'mobile' OR user_id IS NOT NULL", name="api_keys_mobile_user_check"
        ),
    )


class AudioObject(Base):
    __tablename__ = "audio_objects"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    bucket: Mapped[str] = mapped_column(Text, nullable=False)
    object_key: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(Text, nullable=False)
    bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sample_rate: Mapped[int] = mapped_column(Integer, nullable=False)
    channels: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(TSTZ)
    deleted_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        Index("idx_audio_expiry", "expires_at", postgresql_where=text("expires_at IS NOT NULL")),
        Index(
            "idx_audio_objects_live_key",
            "tenant_id",
            "bucket",
            "object_key",
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )


class AudioDeletion(Base):
    __tablename__ = "audio_deletions"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    bucket: Mapped[str] = mapped_column(Text, primary_key=True)
    object_key: Mapped[str] = mapped_column(Text, primary_key=True)
    bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"), nullable=False)
    due_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (Index("idx_audio_deletions_due", "tenant_id", "due_at"),)


class Call(Base):
    __tablename__ = "calls"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    audio_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("audio_objects.id")
    )
    asterisk_uniqueid: Mapped[str] = mapped_column(Text, nullable=False)
    caller_number: Mapped[str | None] = mapped_column(Text)
    dialed_number: Mapped[str | None] = mapped_column(Text)
    direction: Mapped[str | None] = mapped_column(Text)
    agent_extension: Mapped[str | None] = mapped_column(Text)
    caller_extension: Mapped[str | None] = mapped_column(Text)
    dialed_extension: Mapped[str | None] = mapped_column(Text)
    pbx_evidence: Mapped[str | None] = mapped_column(Text)
    raw_caller_number: Mapped[str | None] = mapped_column(Text)
    raw_dialed_number: Mapped[str | None] = mapped_column(Text)
    campaign_id: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(Text)
    external_reference: Mapped[str | None] = mapped_column(Text)
    voicemail_context: Mapped[str | None] = mapped_column(Text)
    voicemail_folder: Mapped[str | None] = mapped_column(Text)
    voicemail_message_id: Mapped[str | None] = mapped_column(Text)
    call_type: Mapped[str] = mapped_column(
        Text, nullable=False, default="answered", server_default=text("'answered'")
    )
    started_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    ended_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    billed_seconds: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    error_code: Mapped[str | None] = mapped_column(Text)
    progress_pct: Mapped[int | None] = mapped_column(SmallInteger)
    progress_detail: Mapped[str | None] = mapped_column(Text)
    recovery_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    last_recovery_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "asterisk_uniqueid", name="calls_tenant_uniqueid_key"),
        CheckConstraint(
            "call_type IN ('answered','no_answer','busy','congestion','failed',"
            "'canceled','voicemail')",
            name="calls_call_type_check",
        ),
        CheckConstraint(
            "direction IS NULL OR direction IN ('inbound','outbound','internal')",
            name="calls_direction_check",
        ),
        CheckConstraint(
            "progress_pct IS NULL OR (progress_pct >= 0 AND progress_pct <= 100)",
            name="calls_progress_pct_check",
        ),
        Index("idx_calls_tenant_started", "tenant_id", text("started_at DESC")),
        Index("idx_calls_tenant_status", "tenant_id", "status"),
        Index(
            "idx_calls_tenant_call_type_started",
            "tenant_id",
            "call_type",
            text("started_at DESC"),
        ),
        Index("idx_calls_tenant_campaign", "tenant_id", "campaign_id", "started_at"),
        Index("idx_calls_tenant_external_reference", "tenant_id", "external_reference"),
        Index(
            "idx_calls_caller_trgm",
            "caller_number",
            postgresql_using="gin",
            postgresql_ops={"caller_number": "gin_trgm_ops"},
        ),
    )


class Contact(Base):
    """Tenant phonebook entry; `phone_number` is stored normalised (see `normalize_call_number`)."""

    __tablename__ = "contacts"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    phone_number: Mapped[str] = mapped_column(String(15), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    company: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(254))
    province: Mapped[str | None] = mapped_column(String(60))
    city: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "phone_number", name="contacts_tenant_phone_key"),
        CheckConstraint(
            "city IS NULL OR province IS NOT NULL", name="contacts_city_province_check"
        ),
        CheckConstraint("phone_number ~ '^[0-9]{3,15}$'", name="contacts_phone_check"),
        Index("idx_contacts_tenant_name", "tenant_id", "name"),
    )


class PbxExtension(Base):
    """Internal extension synced from the PBX; optionally linked to a contact and an operator."""

    __tablename__ = "pbx_extensions"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    extension: Mapped[str] = mapped_column(String(20), nullable=False)
    pbx_name: Mapped[str | None] = mapped_column(String(200))
    active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"), nullable=False)
    contact_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("contacts.id", ondelete="SET NULL")
    )
    user_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    voice_user_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    owner_linked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    owner_managed: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), nullable=False
    )
    synced_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "extension", name="pbx_extensions_tenant_extension_key"),
        CheckConstraint("extension ~ '^[0-9*#]{1,20}$'", name="pbx_extensions_extension_check"),
        Index(
            "pbx_extensions_tenant_user_key",
            "tenant_id",
            "user_id",
            unique=True,
            postgresql_where=text("user_id IS NOT NULL"),
        ),
        Index("idx_pbx_extensions_contact", "contact_id"),
    )


class CallOperatorAssignment(Base):
    __tablename__ = "call_operator_assignments"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    operator_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    agent_extension: Mapped[str] = mapped_column(Text, nullable=False)
    party_role: Mapped[str | None] = mapped_column(Text)
    assignment_source: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(REAL, nullable=False, server_default=text("1"))
    assigned_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    superseded_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        Index(
            "idx_call_operator_assignment_active",
            "tenant_id",
            "operator_id",
            "call_id",
            unique=True,
            postgresql_where=text("superseded_at IS NULL"),
        ),
    )


class Utterance(Base):
    __tablename__ = "utterances"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    channel: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    t_start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    t_end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float | None] = mapped_column(REAL)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB)

    __table_args__ = (
        CheckConstraint("channel IN (0,1)", name="utterances_channel_check"),
        Index("idx_utterances_call", "call_id", "t_start_ms"),
    )


class Transcript(Base):
    __tablename__ = "transcripts"

    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), primary_key=True
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    corrected_text: Mapped[str | None] = mapped_column(Text)
    corrected_at: Mapped[datetime | None] = mapped_column(TSTZ)
    active_revision_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("transcript_revisions.id", ondelete="SET NULL")
    )
    active_asr_revision_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("asr_transcript_revisions.id", ondelete="SET NULL")
    )
    search: Mapped[str] = mapped_column(
        TSVECTOR, Computed("to_tsvector('simple', full_text)", persisted=True)
    )
    asr_model: Mapped[str] = mapped_column(Text, nullable=False)
    asr_version: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (Index("idx_transcripts_search", "search", postgresql_using="gin"),)


class TranscriptRevision(Base):
    __tablename__ = "transcript_revisions"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    source_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    asr_revision_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("asr_transcript_revisions.id", ondelete="SET NULL")
    )
    profile_version: Mapped[str] = mapped_column(Text, nullable=False)
    trigger: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    audio_models: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    text_models: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    ai_provider: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'aiservice'")
    )
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    corrected_text: Mapped[str | None] = mapped_column(Text)
    provider_task_id: Mapped[str | None] = mapped_column(Text)
    provider_model: Mapped[str | None] = mapped_column(Text)
    uncertain_items: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    metrics: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    memory_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    memory_context: Mapped[str | None] = mapped_column(Text)
    memory_sha256: Mapped[str | None] = mapped_column(String(64))
    error_code: Mapped[str | None] = mapped_column(Text)
    error_detail: Mapped[str | None] = mapped_column(Text)
    queued_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(TSTZ)
    provider_submitted_at: Mapped[datetime | None] = mapped_column(TSTZ)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    activated_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "trigger IN ('automatic','manual')", name="transcript_revisions_trigger_check"
        ),
        CheckConstraint(
            "mode IN ('text_only','audio_only','two_stage')",
            name="transcript_revisions_mode_check",
        ),
        CheckConstraint(
            "status IN ('queued','running','validating','succeeded','failed')",
            name="transcript_revisions_status_check",
        ),
        Index("idx_transcript_revisions_call", "call_id", text("created_at DESC")),
        Index("idx_transcript_revisions_pending", "status", "queued_at"),
    )


class TranscriptRevisionSegment(Base):
    __tablename__ = "transcript_revision_segments"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    revision_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("transcript_revisions.id", ondelete="CASCADE"),
        nullable=False,
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    source_utterance_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("utterances.id", ondelete="SET NULL")
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    channel: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    t_start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    t_end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    corrected_text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float | None] = mapped_column(REAL)
    uncertain: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB)

    __table_args__ = (
        CheckConstraint("channel IN (0,1)", name="transcript_revision_segments_channel_check"),
        UniqueConstraint(
            "revision_id", "position", name="transcript_revision_segments_revision_position_key"
        ),
        Index("idx_transcript_revision_segments_revision", "revision_id", "position"),
    )


class AsrStreamShadowJob(Base):
    __tablename__ = "asr_stream_shadow_jobs"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), index=True
    )
    upload_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True))
    auto_audio_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    auto_staged: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    asset_sha256: Mapped[str] = mapped_column(Text)
    mode: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(Text)
    remote_job_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    pipeline_version: Mapped[str | None] = mapped_column(Text)
    next_attempt_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    error_code: Mapped[str | None] = mapped_column(Text)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))

    __table_args__ = (
        Index(
            "ix_asr_stream_shadow_due",
            "tenant_id",
            "next_attempt_at",
            "id",
            postgresql_where=text("completed_at IS NULL"),
        ),
    )


class AsrTranscriptRevision(Base):
    __tablename__ = "asr_transcript_revisions"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    trigger: Mapped[str] = mapped_column(Text, nullable=False)
    full_text: Mapped[str | None] = mapped_column(Text)
    asr_model: Mapped[str | None] = mapped_column(Text)
    asr_version: Mapped[str | None] = mapped_column(Text)
    ai_provider: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'aiservice'")
    )
    asr_identity: Mapped[str | None] = mapped_column(Text)
    speaker_mode: Mapped[str | None] = mapped_column(Text)
    timestamp_source: Mapped[str | None] = mapped_column(Text)
    metrics: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    activated_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        CheckConstraint(
            "status IN ('queued','running','succeeded','failed')",
            name="asr_transcript_revisions_status_check",
        ),
        CheckConstraint(
            "trigger IN ('initial','manual')", name="asr_transcript_revisions_trigger_check"
        ),
        Index("idx_asr_transcript_revisions_call", "call_id", text("created_at DESC")),
    )


class AsrTranscriptRevisionSegment(Base):
    __tablename__ = "asr_transcript_revision_segments"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    revision_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("asr_transcript_revisions.id", ondelete="CASCADE"),
        nullable=False,
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    channel: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    t_start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    t_end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float | None] = mapped_column(REAL)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB)

    __table_args__ = (
        CheckConstraint("channel IN (0,1)", name="asr_revision_segments_channel_check"),
        UniqueConstraint(
            "revision_id", "position", name="asr_revision_segments_revision_position_key"
        ),
        Index("idx_asr_revision_segments_revision", "revision_id", "position"),
    )


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    llm_model: Mapped[str] = mapped_column(Text, nullable=False)
    ai_provider: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'aiservice'")
    )
    decision_provider: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'aiservice'")
    )
    decision_model: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    prompt_version: Mapped[str] = mapped_column(Text, nullable=False)
    system_prompt: Mapped[str | None] = mapped_column(Text)
    memory_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    memory_context: Mapped[str | None] = mapped_column(Text)
    memory_sha256: Mapped[str | None] = mapped_column(String(64))
    raw_output: Mapped[str | None] = mapped_column(Text)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (Index("idx_analysis_runs_call", "call_id", text("created_at DESC")),)


class AnalysisStep(Base):
    __tablename__ = "analysis_steps"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    analysis_run_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    status: Mapped[str] = mapped_column(Text, nullable=False)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    input_text: Mapped[str] = mapped_column(Text, nullable=False)
    input_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    provider_task_id: Mapped[str | None] = mapped_column(Text)
    result_text: Mapped[str | None] = mapped_column(Text)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    poll_generation: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    error_code: Mapped[str | None] = mapped_column(Text)
    error_detail: Mapped[str | None] = mapped_column(Text)
    queued_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(TSTZ)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "kind IN ('map','reduce','extract','repair')",
            name="analysis_steps_kind_check",
        ),
        CheckConstraint(
            "status IN ('queued','submitted','polling','succeeded','failed')",
            name="analysis_steps_status_check",
        ),
        UniqueConstraint(
            "analysis_run_id", "kind", "ordinal", name="analysis_steps_run_kind_ordinal_key"
        ),
        Index("idx_analysis_steps_pending", "status", "queued_at"),
    )


class CallInsight(Base):
    __tablename__ = "call_insights"

    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), primary_key=True
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    summary: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    sentiment: Mapped[str | None] = mapped_column(Text)
    sentiment_score: Mapped[float | None] = mapped_column(REAL)
    sentiment_profile: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    intent: Mapped[str | None] = mapped_column(Text)
    topics: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    ner: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    action_items: Mapped[Any | None] = mapped_column(JSONB)

    __table_args__ = (
        CheckConstraint(
            "sentiment IN ('angry','sad','neutral','satisfied','happy')",
            name="call_insights_sentiment_check",
        ),
        Index("idx_insights_keywords", "keywords", postgresql_using="gin"),
        Index("idx_insights_ner", "ner", postgresql_using="gin"),
    )


class SalesInsight(Base):
    __tablename__ = "sales_insights"
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), primary_key=True
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    analysis_run_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("analysis_runs.id", ondelete="SET NULL")
    )
    taxonomy_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    funnel_stage: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'unknown'")
    )
    outcome: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'unknown'"))
    certainty: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'unknown'"))
    confidence: Mapped[float] = mapped_column(REAL, nullable=False, server_default=text("0"))
    product: Mapped[str | None] = mapped_column(Text)
    objections: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )
    win_loss_reason: Mapped[str | None] = mapped_column(Text)
    next_action: Mapped[str | None] = mapped_column(Text)
    next_action_due_at: Mapped[datetime | None] = mapped_column(TSTZ)
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    __table_args__ = (
        CheckConstraint(
            "funnel_stage IN ('all_calls','effective','qualified','interested',"
            "'follow_up','proposal','won','lost','unknown')",
            name="sales_insights_funnel_stage_check",
        ),
        CheckConstraint(
            "outcome IN ('won','lost','follow_up','interested','not_qualified','unknown')",
            name="sales_insights_outcome_check",
        ),
        CheckConstraint(
            "certainty IN ('explicit','probable','unknown')", name="sales_insights_certainty_check"
        ),
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1", name="sales_insights_confidence_check"
        ),
        Index("idx_sales_insights_tenant_outcome", "tenant_id", "outcome", "certainty"),
    )


class Team(Base):
    __tablename__ = "teams"
    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="teams_tenant_name_key"),)


class TeamMembership(Base):
    __tablename__ = "team_memberships"
    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    team_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False
    )
    operator_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    valid_from: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    valid_to: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    __table_args__ = (
        CheckConstraint(
            "valid_to IS NULL OR valid_to > valid_from",
            name="team_memberships_window_check",
        ),
        Index(
            "idx_team_memberships_operator_window",
            "tenant_id",
            "operator_id",
            "valid_from",
            "valid_to",
        ),
    )


class KpiConfiguration(Base):
    __tablename__ = "kpi_configurations"
    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "version", name="kpi_configurations_tenant_version_key"),
        Index("idx_kpi_configurations_active", "tenant_id", "active"),
    )


class KpiGoal(Base):
    __tablename__ = "kpi_goals"
    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    team_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("teams.id", ondelete="CASCADE")
    )
    metric: Mapped[str] = mapped_column(Text, nullable=False)
    target_value: Mapped[float] = mapped_column(REAL, nullable=False)
    valid_from: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    valid_to: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    __table_args__ = (
        CheckConstraint("valid_to > valid_from", name="kpi_goals_window_check"),
        Index(
            "idx_kpi_goals_scope_window", "tenant_id", "team_id", "metric", "valid_from", "valid_to"
        ),
    )


class CrmOutcome(Base):
    __tablename__ = "crm_outcomes"
    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    external_lead_id: Mapped[str] = mapped_column(Text, nullable=False)
    call_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="SET NULL")
    )
    external_call_reference: Mapped[str | None] = mapped_column(Text)
    customer_id: Mapped[str | None] = mapped_column(Text)
    campaign_id: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(Text)
    channel: Mapped[str | None] = mapped_column(Text)
    owner_reference: Mapped[str | None] = mapped_column(Text)
    funnel_stage: Mapped[str | None] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[int | None] = mapped_column(BigInteger)
    currency: Mapped[str | None] = mapped_column(String(8))
    product: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "external_lead_id", name="crm_outcomes_tenant_lead_key"),
        CheckConstraint(
            "outcome IN ('won','lost','follow_up','interested','not_qualified','unknown')",
            name="crm_outcomes_outcome_check",
        ),
        Index("idx_crm_outcomes_tenant_time", "tenant_id", "occurred_at"),
    )


class OperatorScoreRubric(Base):
    __tablename__ = "operator_score_rubrics"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    criteria: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "version", name="operator_score_rubrics_tenant_version_key"),
        Index("idx_operator_score_rubrics_active", "tenant_id", "active"),
    )


class OperatorCallScore(Base):
    __tablename__ = "operator_call_scores"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    analysis_run_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("analysis_runs.id", ondelete="SET NULL")
    )
    rubric_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("operator_score_rubrics.id", ondelete="SET NULL")
    )
    operator_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    operator_label: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'queued'"))
    total_score: Mapped[float | None] = mapped_column(REAL)
    criteria_scores: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    error_detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        UniqueConstraint("call_id", "analysis_run_id", name="operator_call_scores_call_run_key"),
        Index("idx_operator_call_scores_tenant_operator", "tenant_id", "operator_id", "created_at"),
    )


class OperatorCallCoaching(Base):
    __tablename__ = "operator_call_coachings"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    analysis_run_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("analysis_runs.id", ondelete="SET NULL")
    )
    operator_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    operator_label: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'aiservice'"))
    model: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    prompt_hash: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'queued'"))
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    narrative: Mapped[str | None] = mapped_column(Text)
    embed_text: Mapped[str | None] = mapped_column(Text)
    embedding: Mapped[Any | None] = mapped_column(VectorType())
    embedding_model: Mapped[str | None] = mapped_column(Text)
    vector_status: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'pending'")
    )
    skip_reason: Mapped[str | None] = mapped_column(Text)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        UniqueConstraint("call_id", "analysis_run_id", name="operator_call_coachings_call_run_key"),
        Index("idx_operator_call_coachings_operator", "tenant_id", "operator_id", "created_at"),
    )


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    owner_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    call_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="SET NULL")
    )
    title: Mapped[str | None] = mapped_column(Text)
    mode: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'normal'"))
    # {platform, chat_id, bot_id, message_id} when this conversation came from a messenger bot.
    messenger_channel: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    archived_at: Mapped[datetime | None] = mapped_column(TSTZ)
    pinned_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("mode IN ('normal','training')", name="chat_conversations_mode_check"),
        Index("idx_chat_conversations_owner", "tenant_id", "owner_id", text("updated_at DESC")),
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    conversation_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("chat_conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    role: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'succeeded'"))
    model: Mapped[str | None] = mapped_column(Text)
    sources: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    attachments: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    ordinal: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        server_default=text("nextval('chat_messages_ordinal_seq')"),
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (Index("idx_chat_messages_conversation", "conversation_id", "ordinal"),)


class AssistantExport(Base):
    __tablename__ = "assistant_exports"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    user_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    conversation_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("chat_conversations.id", ondelete="SET NULL")
    )
    dataset: Mapped[str] = mapped_column(Text, nullable=False)
    format: Mapped[str] = mapped_column(Text, nullable=False)
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    storage_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    filters: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        Index(
            "idx_assistant_exports_expiry",
            "expires_at",
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )


class AssistantRun(Base):
    __tablename__ = "assistant_runs"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    owner_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    conversation_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("chat_conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_message_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=False
    )
    assistant_message_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("chat_messages.id", ondelete="SET NULL")
    )
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default=text("'queued'"))
    next_sequence: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("1"))
    last_event_sequence: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    last_event_type: Mapped[str | None] = mapped_column(String(64))
    last_event_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "owner_id", "idempotency_key", name="assistant_runs_idempotency_key"
        ),
        Index("idx_assistant_runs_conversation_status", "conversation_id", "status"),
    )


class AssistantRunEvent(Base):
    __tablename__ = "assistant_run_events"

    run_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("assistant_runs.id", ondelete="CASCADE"), primary_key=True
    )
    sequence: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    event: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class OrganizationMemory(Base):
    __tablename__ = "organization_memories"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    logical_key: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    supersedes_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("organization_memories.id", ondelete="SET NULL")
    )
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    structured_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )
    applies_to: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default=text("'draft'"))
    source_conversation_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("chat_conversations.id", ondelete="SET NULL")
    )
    source_message_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("chat_messages.id", ondelete="SET NULL")
    )
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    approved_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    lock_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    idempotency_key: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(TSTZ)
    archived_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        CheckConstraint(
            "category IN ('organization_profile','products_services','terminology',"
            "'policies','analysis_rules','freeform')",
            name="organization_memories_category_check",
        ),
        CheckConstraint(
            "status IN ('draft','active','rejected','superseded','archived')",
            name="organization_memories_status_check",
        ),
        CheckConstraint("version > 0", name="organization_memories_version_check"),
        CheckConstraint("lock_version > 0", name="organization_memories_lock_version_check"),
        UniqueConstraint(
            "tenant_id", "logical_key", "version", name="organization_memories_version_key"
        ),
        UniqueConstraint(
            "tenant_id", "idempotency_key", name="organization_memories_idempotency_key"
        ),
        Index("idx_organization_memories_tenant_status", "tenant_id", "status", "category"),
    )


class AssistantToolRun(Base):
    __tablename__ = "assistant_tool_runs"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    conversation_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("chat_conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_message_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=False
    )
    assistant_message_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("chat_messages.id", ondelete="SET NULL")
    )
    tool_call_id: Mapped[str] = mapped_column(String(100), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    arguments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    result_preview: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error_code: Mapped[str | None] = mapped_column(String(80))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        UniqueConstraint("conversation_id", "tool_call_id", name="assistant_tool_runs_call_key"),
        Index("idx_assistant_tool_runs_message", "user_message_id", "started_at"),
    )


class TranscriptChunk(Base):
    __tablename__ = "transcript_chunks"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[Any | None] = mapped_column(VectorType())
    source_revision_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("transcript_revisions.id", ondelete="SET NULL")
    )
    embedding_model: Mapped[str | None] = mapped_column(Text)
    embedding_provider: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'aiservice'")
    )
    vector_status: Mapped[str] = mapped_column(
        String(24), nullable=False, server_default=text("'pending'")
    )
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    last_attempt_at: Mapped[datetime | None] = mapped_column(TSTZ)
    next_retry_at: Mapped[datetime | None] = mapped_column(TSTZ)
    error_detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (UniqueConstraint("call_id", "ordinal"),)


class OrgKnowledgeChunk(Base):
    __tablename__ = "org_knowledge_chunks"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    source_type: Mapped[str] = mapped_column(Text, nullable=False)
    source_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    call_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE")
    )
    access: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'tenant'"))
    title: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    source_updated_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    embedding: Mapped[Any | None] = mapped_column(VectorType())
    embedding_model: Mapped[str | None] = mapped_column(Text)
    embedding_provider: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'aiservice'")
    )
    vector_status: Mapped[str] = mapped_column(
        String(24), nullable=False, server_default=text("'pending'")
    )
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    last_attempt_at: Mapped[datetime | None] = mapped_column(TSTZ)
    next_retry_at: Mapped[datetime | None] = mapped_column(TSTZ)
    error_detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (UniqueConstraint("source_type", "source_id", "ordinal"),)


class CallKnowledge(Base):
    __tablename__ = "call_knowledge"

    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), primary_key=True
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    operator_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[Any | None] = mapped_column(VectorType())
    embedding_model: Mapped[str | None] = mapped_column(Text)
    embedding_provider: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'aiservice'")
    )
    vector_status: Mapped[str] = mapped_column(String(24), nullable=False)
    graph_status: Mapped[str] = mapped_column(String(24), nullable=False)
    indexed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    error_detail: Mapped[str | None] = mapped_column(Text)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    last_attempt_at: Mapped[datetime | None] = mapped_column(TSTZ)
    next_retry_at: Mapped[datetime | None] = mapped_column(TSTZ)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'open'"))
    priority: Mapped[str | None] = mapped_column(Text)
    due_date: Mapped[date | None] = mapped_column(Date)
    source_phone: Mapped[str | None] = mapped_column(Text)
    assignee_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    origin: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'analysis'"))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    completed_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('open','in_progress','done')", name="follow_up_tasks_status_check"
        ),
        CheckConstraint(
            "priority IS NULL OR priority IN ('low','normal','high')",
            name="follow_up_tasks_priority_check",
        ),
        CheckConstraint("btrim(title) <> ''", name="follow_up_tasks_title_check"),
        CheckConstraint("origin IN ('analysis','manual')", name="follow_up_tasks_origin_check"),
        CheckConstraint("version >= 1", name="follow_up_tasks_version_check"),
        Index("idx_tasks_assignee", "tenant_id", "assignee_id", "status", "due_date", "id"),
        Index("idx_tasks_updated", "tenant_id", "updated_at", "id"),
        Index("idx_follow_up_tasks_call", "call_id", "created_at"),
        Index("idx_follow_up_tasks_tenant_status", "tenant_id", "status", "due_date"),
    )


class FollowUpTaskEvent(Base):
    __tablename__ = "follow_up_task_events"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    task_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("follow_up_tasks.id", ondelete="CASCADE")
    )
    actor_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    kind: Mapped[str] = mapped_column(Text)
    changes: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        CheckConstraint("kind IN ('created','updated','note')", name="task_events_kind_check"),
        Index("idx_task_events_task", "tenant_id", "task_id", "created_at", "id"),
    )


MEETING_STATUSES = (
    "receiving",
    "processing",
    "complete",
    "failed_retryable",
    "failed_terminal",
    "canceled",
)
MEETING_CHUNK_STATUSES = ("received", "queued", "transcribing", "transcribed", "failed")


def _in_list(values: tuple[str, ...]) -> str:
    return ",".join(f"'{value}'" for value in values)


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    owner_user_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("users.id"))
    client_meeting_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True))
    title: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default=text("'receiving'"))
    started_at: Mapped[datetime] = mapped_column(TSTZ)
    ended_at: Mapped[datetime | None] = mapped_column(TSTZ)
    finish_requested_at: Mapped[datetime | None] = mapped_column(TSTZ)
    duration_ms: Mapped[int | None] = mapped_column(BigInteger)
    sample_rate: Mapped[int] = mapped_column(Integer, server_default=text("16000"))
    channels: Mapped[int] = mapped_column(SmallInteger, server_default=text("1"))
    app_version: Mapped[str | None] = mapped_column(Text)
    total_chunks: Mapped[int | None] = mapped_column(Integer)
    received_chunks: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    processed_chunks: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    received_ms: Mapped[int] = mapped_column(BigInteger, server_default=text("0"))
    reserved_seconds: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    reserved_blocks: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    billed_seconds: Mapped[int | None] = mapped_column(Integer)
    speaker_count: Mapped[int | None] = mapped_column(Integer)
    error_code: Mapped[str | None] = mapped_column(Text)
    progress_pct: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    progress_detail: Mapped[str | None] = mapped_column(Text)
    audio_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("audio_objects.id", ondelete="SET NULL")
    )
    input_kind: Mapped[str] = mapped_column(Text, server_default=text("'audio'"))
    # The output type chosen before recording; null means the builtin minutes pipeline.
    output_type_code: Mapped[str | None] = mapped_column(Text)
    output_type_version: Mapped[int | None] = mapped_column(Integer)
    minutes_requested_version: Mapped[int | None] = mapped_column(Integer)
    audio_error_code: Mapped[str | None] = mapped_column(Text)
    output_type_input_values: Mapped[dict[str, Any]] = mapped_column(
        JSONB, server_default=text("'{}'::jsonb")
    )
    transcript_sha256: Mapped[str | None] = mapped_column(Text)
    transcript_received_at: Mapped[datetime | None] = mapped_column(TSTZ)
    asr_identity: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("tenant_id", "client_meeting_id", name="meetings_client_unique"),
        CheckConstraint("input_kind IN ('audio','text')", name="meetings_input_kind_check"),
        CheckConstraint(f"status IN ({_in_list(MEETING_STATUSES)})", name="meetings_status_check"),
        CheckConstraint("progress_pct BETWEEN 0 AND 100", name="meetings_progress_pct_check"),
        Index("idx_meetings_owner", "tenant_id", "owner_user_id", text("started_at DESC")),
        Index("idx_meetings_tenant_started", "tenant_id", text("started_at DESC")),
        Index("idx_meetings_status", "status", "updated_at"),
    )


class MeetingSendCancellation(Base):
    __tablename__ = "meeting_send_cancellations"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), primary_key=True
    )
    client_meeting_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    owner_user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )


class MeetingChunk(Base):
    __tablename__ = "meeting_chunks"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    meeting_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE")
    )
    seq: Mapped[int] = mapped_column(Integer)
    t_start_ms: Mapped[int] = mapped_column(BigInteger)
    t_end_ms: Mapped[int] = mapped_column(BigInteger)
    audio_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("audio_objects.id", ondelete="SET NULL")
    )
    sha256: Mapped[str] = mapped_column(Text)
    bytes: Mapped[int] = mapped_column(BigInteger)
    duration_ms: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    device_text: Mapped[Any | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(Text, server_default=text("'received'"))
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    error_code: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("meeting_id", "seq", name="meeting_chunks_seq_unique"),
        CheckConstraint("seq >= 0", name="meeting_chunks_seq_check"),
        CheckConstraint(
            f"status IN ({_in_list(MEETING_CHUNK_STATUSES)})", name="meeting_chunks_status_check"
        ),
        Index("idx_meeting_chunks_status", "status", "updated_at"),
    )


class MeetingSegment(Base):
    __tablename__ = "meeting_segments"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    meeting_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE")
    )
    chunk_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meeting_chunks.id", ondelete="CASCADE")
    )
    t_start_ms: Mapped[int] = mapped_column(BigInteger)
    t_end_ms: Mapped[int] = mapped_column(BigInteger)
    speaker_idx: Mapped[int | None] = mapped_column(SmallInteger)
    # Spoken over another voice; the line then repeats once per speaker with the same times.
    overlap: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    # How sure the on-device match was, 0..100; None when the app did not say.
    speaker_confidence: Mapped[int | None] = mapped_column(SmallInteger)
    source: Mapped[str] = mapped_column(Text, server_default=text("'server_asr'"))
    # Declared last: the attribute name shadows sqlalchemy's text() inside this class body.
    text: Mapped[str] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(
            "source IN ('server_asr','device_asr')", name="meeting_segments_source_check"
        ),
        Index("idx_meeting_segments_time", "meeting_id", "t_start_ms"),
        Index("idx_meeting_segments_chunk", "chunk_id"),
    )


class MeetingChunkSpeaker(Base):
    __tablename__ = "meeting_chunk_speakers"

    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    chunk_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meeting_chunks.id", ondelete="CASCADE"), primary_key=True
    )
    local_idx: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    speech_ms: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    # float32 voice embedding; sensitive, never logged or exported.
    embedding: Mapped[bytes | None] = mapped_column(LargeBinary)


class MeetingSpeaker(Base):
    __tablename__ = "meeting_speakers"

    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    meeting_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True
    )
    speaker_idx: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    label: Mapped[str] = mapped_column(Text)
    user_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    # The profile the app matched this speaker to; empty for unknown voices.
    profile_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("speaker_profiles.id", ondelete="SET NULL")
    )
    total_ms: Mapped[int] = mapped_column(BigInteger, server_default=text("0"))


class MeetingAttendee(Base):
    """A person the app user marked as present before recording (see migration 0116)."""

    __tablename__ = "meeting_attendees"

    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    meeting_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True
    )
    # The app's own id for the person; kept even when the server has no such profile yet.
    profile_client_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    profile_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("speaker_profiles.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SpeakerSyncState(Base):
    """Per-tenant change counter for speaker profile sync (see migration 0106)."""

    __tablename__ = "speaker_sync_state"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    seq: Mapped[int] = mapped_column(BigInteger, server_default=text("0"))


class SpeakerProfile(Base):
    """A person a Jalase-Negar user defined; voiceprints are what the phone learned about them."""

    __tablename__ = "speaker_profiles"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    owner_user_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("users.id"))
    # Chosen by the app so a retried create never makes a second person.
    client_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True))
    display_name: Mapped[str] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(Text, server_default=text("'private'"))
    # Once shared, colleagues must hear about it when the profile is made private or deleted.
    was_shared: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    version: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    change_seq: Mapped[int] = mapped_column(BigInteger)
    consent_at: Mapped[datetime | None] = mapped_column(TSTZ)
    consent_version: Mapped[str | None] = mapped_column(Text)
    deleted_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("tenant_id", "client_id", name="speaker_profiles_client_unique"),
        CheckConstraint(
            "char_length(display_name) BETWEEN 1 AND 80", name="speaker_profiles_name_check"
        ),
        CheckConstraint(
            "visibility IN ('private','org')", name="speaker_profiles_visibility_check"
        ),
        CheckConstraint("version >= 1", name="speaker_profiles_version_check"),
        Index("idx_speaker_profiles_changes", "tenant_id", "change_seq"),
    )


class SpeakerVoiceprint(Base):
    """One enrolment sample's embedding; the bytes are encrypted, never logged or exported."""

    __tablename__ = "speaker_voiceprints"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    profile_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("speaker_profiles.id", ondelete="CASCADE")
    )
    client_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True))
    model_id: Mapped[str] = mapped_column(Text)
    model_version: Mapped[str] = mapped_column(Text)
    dim: Mapped[int] = mapped_column(SmallInteger)
    embedding: Mapped[bytes] = mapped_column(LargeBinary)
    quality: Mapped[int | None] = mapped_column(SmallInteger)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "profile_id", "client_id", "model_id", name="speaker_voiceprints_sample_unique"
        ),
        CheckConstraint("dim BETWEEN 16 AND 2048", name="speaker_voiceprints_dim_check"),
        Index("idx_speaker_voiceprints_profile", "profile_id"),
    )


class MeetingAnalysisStep(Base):
    __tablename__ = "meeting_analysis_steps"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    meeting_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE")
    )
    kind: Mapped[str] = mapped_column(Text)
    ordinal: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    idempotency_key: Mapped[str] = mapped_column(Text, unique=True)
    status: Mapped[str] = mapped_column(Text, server_default=text("'pending'"))
    input_digest: Mapped[str | None] = mapped_column(Text)
    output: Mapped[Any | None] = mapped_column(JSONB)
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    error_code: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "kind IN ('block_summary','final_minutes','extract','repair')",
            name="meeting_analysis_steps_kind_check",
        ),
        CheckConstraint(
            "status IN ('pending','running','done','failed')",
            name="meeting_analysis_steps_status_check",
        ),
        Index("idx_meeting_steps_meeting", "meeting_id", "kind", "ordinal"),
    )


class MeetingMinutes(Base):
    __tablename__ = "meeting_minutes"

    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    meeting_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True
    )
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    content_md: Mapped[str] = mapped_column(Text)
    structured: Mapped[Any | None] = mapped_column(JSONB)
    model: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str | None] = mapped_column(Text)
    prompt_sha256: Mapped[str | None] = mapped_column(Text)
    is_selected: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (CheckConstraint("version >= 1", name="meeting_minutes_version_check"),)


class MeetingDocument(Base):
    """A document an output type made from a meeting's transcript; one per meeting and type."""

    __tablename__ = "meeting_documents"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    meeting_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE")
    )
    output_type_code: Mapped[str] = mapped_column(String(40), nullable=False)
    output_type_version: Mapped[int] = mapped_column(Integer, nullable=False)
    input_values: Mapped[Any] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    user_note: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="queued")
    error_code: Mapped[str | None] = mapped_column(String(64))
    progress_pct: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (UniqueConstraint("meeting_id", "output_type_code"),)


class MeetingDocumentVersion(Base):
    __tablename__ = "meeting_document_versions"

    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    document_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("meeting_documents.id", ondelete="CASCADE"),
        primary_key=True,
    )
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    markdown: Mapped[str] = mapped_column(Text, nullable=False)
    structured: Mapped[Any | None] = mapped_column(JSONB)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    model: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str | None] = mapped_column(Text)
    prompt_sha256: Mapped[str | None] = mapped_column(Text)
    is_selected: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())


class TenantAiInstruction(Base):
    """Organization-written text appended to the coach or meeting-minutes prompt."""

    __tablename__ = "tenant_ai_instructions"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    scope: Mapped[str] = mapped_column(Text, primary_key=True)
    instructions: Mapped[str] = mapped_column(Text)
    updated_by_type: Mapped[str] = mapped_column(Text)
    updated_by: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "scope IN ('coach','meeting','contact_summary')",
            name="tenant_ai_instructions_scope_check",
        ),
        CheckConstraint(
            "updated_by_type IN ('user','staff')", name="tenant_ai_instructions_actor_check"
        ),
        CheckConstraint(
            "char_length(instructions) <= 8000", name="tenant_ai_instructions_length_check"
        ),
    )


class MeetingEvent(Base):
    __tablename__ = "meeting_events"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    meeting_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE")
    )
    step_key: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("meeting_id", "step_key", name="meeting_events_step_unique"),
        Index("idx_meeting_events_meeting", "meeting_id", "created_at"),
    )


class MeetingPairingCode(Base):
    """One-time code that the app swaps for a personal token. Control database only."""

    __tablename__ = "meeting_pairing_codes"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    code_hash: Mapped[str] = mapped_column(Text, unique=True)
    label: Mapped[str | None] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(TSTZ)
    used_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (Index("idx_meeting_pairing_user", "user_id", "created_at"),)


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    ai_provider: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'aiservice'")
    )
    ai_model: Mapped[str | None] = mapped_column(Text)
    ai_attempts: Mapped[list[dict[str, object]] | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    run_after: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    locked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_detail: Mapped[str | None] = mapped_column(Text)
    queued_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(TSTZ)
    provider_submitted_at: Mapped[datetime | None] = mapped_column(TSTZ)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "kind IN ('asr','emotion','correction','llm','notify')", name="jobs_kind_check"
        ),
        Index(
            "idx_jobs_run",
            "status",
            "run_after",
            postgresql_where=text("status IN ('queued','failed_retryable')"),
        ),
    )


class AnalysisCapacityLease(Base):
    __tablename__ = "analysis_capacity_leases"

    job_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    owner: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, index=True)


class JobOutbox(Base):
    __tablename__ = "job_outbox"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    job_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    queue_name: Mapped[str] = mapped_column(Text, nullable=False)
    function_name: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    available_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    dispatched_at: Mapped[datetime | None] = mapped_column(TSTZ)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        Index(
            "idx_job_outbox_pending",
            "available_at",
            postgresql_where=text("dispatched_at IS NULL"),
        ),
    )


class ProcessingEvent(Base):
    __tablename__ = "processing_events"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'info'"))
    status: Mapped[str | None] = mapped_column(Text)
    progress_pct: Mapped[int | None] = mapped_column(SmallInteger)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_detail: Mapped[str | None] = mapped_column(Text)
    step_key: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "kind IN ('pipeline','asr','emotion','correction','llm','notify')",
            name="processing_events_kind_check",
        ),
        CheckConstraint(
            "level IN ('info','success','warning','error')",
            name="processing_events_level_check",
        ),
        CheckConstraint(
            "progress_pct IS NULL OR (progress_pct >= 0 AND progress_pct <= 100)",
            name="processing_events_progress_pct_check",
        ),
        Index("idx_processing_events_call", "call_id", "created_at"),
        Index(
            "uq_processing_events_call_step",
            "call_id",
            "step_key",
            unique=True,
            postgresql_where=text("step_key IS NOT NULL"),
        ),
    )


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True), ForeignKey("calls.id"))
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    seconds_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    toman_delta: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reservation_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    meeting_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="ledger_entries_tenant_idem_key"),
        CheckConstraint(
            "kind IN ('topup','reservation','settlement','release','adjustment',"
            "'subscription_credit','credit_purchase','expiration','refund')",
            name="ledger_entries_kind_check",
        ),
        Index("idx_ledger_tenant_created", "tenant_id", text("created_at DESC")),
    )


class CreditReservation(Base):
    __tablename__ = "credit_reservations"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    call_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True), ForeignKey("calls.id"))
    meeting_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE")
    )
    seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    toman: Mapped[int] = mapped_column(BigInteger, nullable=False)
    price_per_minute_toman: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    free_seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    status: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('held','settled','released')", name="credit_reservations_status_check"
        ),
        CheckConstraint(
            "num_nonnulls(call_id, meeting_id) = 1", name="credit_reservations_target_check"
        ),
    )


class TenantBalanceCache(Base):
    __tablename__ = "tenant_balance_cache"
    api_change: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("0"))

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    toman: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class Package(Base):
    __tablename__ = "packages"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    price_toman: Mapped[int] = mapped_column(Integer, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class TokenPackage(Base):
    __tablename__ = "token_packages"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    tokens: Mapped[int] = mapped_column(BigInteger, nullable=False)
    price_toman: Mapped[int] = mapped_column(Integer, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    product: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'sedasanj'")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    public: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    is_trial: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    sellable: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    product: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'sedasanj'")
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class PlanVersion(Base):
    __tablename__ = "plan_versions"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    plan_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("plans.id"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_price_toman: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    annual_price_toman: Mapped[int | None] = mapped_column(Integer)
    base_operators: Mapped[int] = mapped_column(Integer, nullable=False)
    intro_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    overage_price_per_minute_toman: Mapped[int] = mapped_column(Integer, nullable=False)
    assistant_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    assistant_monthly_messages: Mapped[int] = mapped_column(Integer, nullable=False)
    assistant_source_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    assistant_model: Mapped[str | None] = mapped_column(Text)
    llm_monthly_tokens: Mapped[int | None] = mapped_column(BigInteger)
    allows_extra_operators: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    extra_operator_monthly_toman: Mapped[int | None] = mapped_column(Integer)
    extra_operator_annual_toman: Mapped[int | None] = mapped_column(Integer)
    trial_days: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'draft'"))
    effective_at: Mapped[datetime | None] = mapped_column(TSTZ)
    published_at: Mapped[datetime | None] = mapped_column(TSTZ)
    retired_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )

    __table_args__ = (
        UniqueConstraint("plan_id", "version", name="plan_versions_plan_version_key"),
        CheckConstraint(
            "annual_price_toman IS NULL OR annual_price_toman >= 0",
            name="plan_versions_annual_price_nonnegative_check",
        ),
        CheckConstraint(
            "monthly_price_toman >= 0 AND base_operators >= 0 AND intro_minutes >= 0",
            name="plan_versions_nonnegative_check",
        ),
        CheckConstraint(
            "status IN ('draft','published','retired')", name="plan_versions_status_check"
        ),
    )


class StoragePlanVersion(Base):
    __tablename__ = "storage_plan_versions"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    product: Mapped[str] = mapped_column(String(32))
    code: Mapped[str] = mapped_column(String(32))
    revision: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(120))
    capacity_bytes: Mapped[int] = mapped_column(BigInteger)
    price_toman: Mapped[int] = mapped_column(BigInteger)
    term_days: Mapped[int] = mapped_column(Integer)
    web_enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    retention_days: Mapped[int | None] = mapped_column(Integer)
    delete_minute: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16), server_default=text("'draft'"))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())
    published_at: Mapped[datetime | None] = mapped_column(TSTZ)
    retired_at: Mapped[datetime | None] = mapped_column(TSTZ)


class StorageTerm(Base):
    __tablename__ = "storage_terms"

    order_item_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("order_items.id"), primary_key=True
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    plan_version_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True))
    capacity_bytes: Mapped[int] = mapped_column(BigInteger)
    retention_days: Mapped[int | None] = mapped_column(Integer)
    delete_minute: Mapped[int | None] = mapped_column(Integer)
    starts_at: Mapped[datetime] = mapped_column(TSTZ)
    ends_at: Mapped[datetime] = mapped_column(TSTZ)
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)


class StorageRollout(Base):
    __tablename__ = "storage_rollouts"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    checkout: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    enforce: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    rotation: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    retention: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    delete_enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    gift_bytes: Mapped[int] = mapped_column(BigInteger)
    gift_revision: Mapped[int] = mapped_column(Integer)
    pending_gift_bytes: Mapped[int | None] = mapped_column(BigInteger)
    pending_gift_revision: Mapped[int | None] = mapped_column(Integer)
    gift_effective_at: Mapped[datetime | None] = mapped_column(TSTZ)
    revision: Mapped[int] = mapped_column(Integer, server_default=text("1"))


class StorageReservation(Base):
    __tablename__ = "storage_reservations"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    object_key: Mapped[str] = mapped_column(Text, primary_key=True)
    bucket: Mapped[str] = mapped_column(Text)
    bytes: Mapped[int] = mapped_column(BigInteger)
    expires_at: Mapped[datetime] = mapped_column(TSTZ)


class StorageManagedAudio(Base):
    __tablename__ = "storage_managed_audio"

    audio_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("audio_objects.id", ondelete="CASCADE"), primary_key=True
    )
    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    plan_version_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    gift_revision: Mapped[int | None] = mapped_column(Integer)
    due_at: Mapped[datetime | None] = mapped_column(TSTZ)
    queued_at: Mapped[datetime | None] = mapped_column(TSTZ)
    next_attempt_at: Mapped[datetime | None] = mapped_column(TSTZ)
    purged_at: Mapped[datetime | None] = mapped_column(TSTZ)
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    rotation_exempt: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    queued_by_rotation: Mapped[bool | None] = mapped_column(Boolean)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    plan_version_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("plan_versions.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    billing_period: Mapped[str] = mapped_column(String(16), nullable=False)
    period_start: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    period_end: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    cancel_at_period_end: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    next_plan_version_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("plan_versions.id")
    )
    base_operators: Mapped[int] = mapped_column(Integer, nullable=False)
    extra_operators: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    price_per_minute_toman: Mapped[int] = mapped_column(Integer, nullable=False)
    assistant_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    assistant_monthly_messages: Mapped[int] = mapped_column(Integer, nullable=False)
    assistant_source_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    assistant_model: Mapped[str | None] = mapped_column(Text)
    llm_monthly_tokens: Mapped[int | None] = mapped_column(BigInteger)
    intro_credit_issued_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending_payment','trialing','active','expired','canceled')",
            name="subscriptions_status_check",
        ),
        CheckConstraint(
            "billing_period IN ('trial','monthly','annual','legacy')",
            name="subscriptions_period_check",
        ),
        Index("idx_subscriptions_tenant_status", "tenant_id", "status", "period_end"),
    )


class SubscriptionExtra(Base):
    __tablename__ = "subscription_extras"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    subscription_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_toman: Mapped[int] = mapped_column(BigInteger, nullable=False)
    effective_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    ends_at: Mapped[datetime | None] = mapped_column(TSTZ)


class SubscriptionChange(Base):
    __tablename__ = "subscription_changes"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    subscription_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    target_plan_version_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("plan_versions.id")
    )
    requested_extra_operators: Mapped[int | None] = mapped_column(Integer)
    effective_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    order_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    request_hash: Mapped[str | None] = mapped_column(String(64))
    previous_plan_version_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    previous_extra_operators: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled','pending_payment','applied','canceled','failed')",
            name="subscription_changes_status_check",
        ),
        Index(
            "subscription_changes_tenant_idem_key",
            "tenant_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, server_default=text("'draft'"))
    amount_toman: Mapped[int] = mapped_column(BigInteger, nullable=False)
    callback_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    customer_name: Mapped[str] = mapped_column(Text, nullable=False)
    customer_email: Mapped[str] = mapped_column(CITEXT, nullable=False)
    customer_mobile: Mapped[str] = mapped_column(String(20), nullable=False)
    invoice_profile: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    terms_version: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'1'")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    paid_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="orders_tenant_idem_key"),
        CheckConstraint("amount_toman >= 0", name="orders_amount_nonnegative_check"),
        CheckConstraint(
            "status IN ('draft','pending_payment','paid','canceled',"
            "'partially_refunded','refunded')",
            name="orders_status_check",
        ),
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    order_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_toman: Mapped[int] = mapped_column(BigInteger, nullable=False)
    total_toman: Mapped[int] = mapped_column(BigInteger, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )


class PaymentAttempt(Base):
    __tablename__ = "payment_attempts"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    order_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("orders.id"), nullable=False
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    gateway: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    amount_rial: Mapped[int] = mapped_column(BigInteger, nullable=False)
    authority: Mapped[str | None] = mapped_column(String(255))
    ref_id: Mapped[str | None] = mapped_column(String(128))
    order_ref: Mapped[int | None] = mapped_column(BigInteger)
    rrn: Mapped[str | None] = mapped_column(String(64))
    card_pan: Mapped[str | None] = mapped_column(String(32))
    failure_code: Mapped[str | None] = mapped_column(String(64))
    response_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    callback_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    check_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    last_checked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(TSTZ)
    settled_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        CheckConstraint(
            "status IN ('redirected','canceled','pending_verification','failed','verified',"
            "'expired','superseded')",
            name="payment_attempts_status_check",
        ),
    )


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    order_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("orders.id"), unique=True, nullable=False
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    amount_toman: Mapped[int] = mapped_column(BigInteger, nullable=False)
    net_toman: Mapped[int] = mapped_column(BigInteger, nullable=False)
    tax_toman: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("0"))
    tax_percent: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    lines: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'")
    )
    profile_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("amount_toman >= 0", name="invoices_amount_nonnegative_check"),
    )


class Refund(Base):
    __tablename__ = "refunds"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    order_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("orders.id"), nullable=False
    )
    payment_attempt_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("payment_attempts.id")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    amount_toman: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    method: Mapped[str] = mapped_column(String(24), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    gateway_reference: Mapped[str | None] = mapped_column(String(128))
    response_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="refunds_tenant_idem_key"),
        CheckConstraint("amount_toman > 0", name="refunds_amount_check"),
        CheckConstraint("status IN ('pending','completed','failed')", name="refunds_status_check"),
        CheckConstraint("method IN ('reverse','manual')", name="refunds_method_check"),
    )


class CreditGrant(Base):
    __tablename__ = "credit_grants"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    total_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    remaining_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    __table_args__ = (
        Index("idx_credit_grants_available", "tenant_id", "expires_at", "created_at"),
        CheckConstraint(
            "source IN ('monthly_plan','credit_purchase','prepaid','legacy',"
            "'admin_adjustment','intro_bonus')",
            name="credit_grants_source_check",
        ),
    )


class ReservationAllocation(Base):
    __tablename__ = "reservation_allocations"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    reservation_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("credit_reservations.id", ondelete="CASCADE"),
        nullable=False,
    )
    grant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("credit_grants.id"), nullable=False
    )
    seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    __table_args__ = (
        UniqueConstraint("reservation_id", "grant_id", name="reservation_allocations_key"),
    )


class AssistantUsage(Base):
    __tablename__ = "assistant_usage"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    user_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    message_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("chat_messages.id", ondelete="SET NULL")
    )
    period_start: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    model: Mapped[str | None] = mapped_column(Text)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    completion_tokens: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    __table_args__ = (Index("idx_assistant_usage_period", "tenant_id", "period_start", "status"),)


class SmsTemplate(Base):
    """Admin-managed SMS configuration for one notification event (control database)."""

    __tablename__ = "sms_templates"

    event_key: Mapped[str] = mapped_column(Text, primary_key=True)
    template_id: Mapped[int | None] = mapped_column(BigInteger)
    mode: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'smsir'"))
    negin_template_index: Mapped[int | None] = mapped_column(BigInteger)
    message_text: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    # SMS.ir parameter name -> canonical value key of the event (for example CODE -> ORG).
    parameters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class SmsDelivery(Base):
    """One queued or sent notification SMS; ``dedupe_key`` makes enqueueing idempotent."""

    __tablename__ = "sms_deliveries"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    event_key: Mapped[str] = mapped_column(Text, nullable=False)
    tenant_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    mobile: Mapped[str] = mapped_column(Text, nullable=False)
    params: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    dedupe_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(TSTZ)


class TokenGrant(Base):
    """Purchased or staff-granted LLM tokens that extend a plan's monthly budget."""

    __tablename__ = "token_grants"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    total_tokens: Mapped[int] = mapped_column(BigInteger, nullable=False)
    remaining_tokens: Mapped[int] = mapped_column(BigInteger, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class JalaseCreditLedger(Base):
    """Append-only movements of bought, gifted and spent Jalase-Negar tokens.

    The monthly plan allowance is not a stored grant, so it is deliberately
    outside this ledger; `balance_after` is the remaining *extra* credit, the
    same number `usage.bonus_hours` derives from the grants.
    """

    __tablename__ = "jalase_credit_ledger"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    delta_tokens: Mapped[int] = mapped_column(BigInteger, nullable=False)
    balance_after: Mapped[int] = mapped_column(BigInteger, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    description: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="jalase_credit_ledger_idem_key"),
        CheckConstraint("balance_after >= 0", name="jalase_credit_ledger_balance_check"),
        Index(
            "idx_jalase_credit_ledger_tenant_time",
            "tenant_id",
            "created_at",
        ),
    )


class AiUsageEvent(Base):
    """One provider-reported token count. Counts are never estimated (`usage_source`)."""

    __tablename__ = "ai_usage_events"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    feature: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    origin: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(Text)
    prompt_tokens: Mapped[int | None] = mapped_column(BigInteger)
    completion_tokens: Mapped[int | None] = mapped_column(BigInteger)
    total_tokens: Mapped[int | None] = mapped_column(BigInteger)
    usage_source: Mapped[str] = mapped_column(Text, nullable=False)
    audio_seconds: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    provider_task_id: Mapped[str | None] = mapped_column(Text)
    call_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    dedupe_key: Mapped[str | None] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class InstallationRequest(Base):
    __tablename__ = "installation_requests"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    order_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True), ForeignKey("orders.id"))
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    pbx_type: Mapped[str] = mapped_column(Text, nullable=False)
    pbx_version: Mapped[str | None] = mapped_column(Text)
    extension_count: Mapped[int] = mapped_column(Integer, nullable=False)
    connection_method: Mapped[str] = mapped_column(Text, nullable=False)
    technical_contact: Mapped[str] = mapped_column(Text, nullable=False)
    preferred_time: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    internal_notes: Mapped[str | None] = mapped_column(Text)
    scheduled_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('requested','paid','reviewing','scheduled',"
            "'in_progress','completed','canceled')",
            name="installation_requests_status_check",
        ),
    )


class ContactLead(Base):
    __tablename__ = "contact_leads"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    organization: Mapped[str] = mapped_column(Text, nullable=False)
    mobile: Mapped[str] = mapped_column(String(20), nullable=False)
    email: Mapped[str] = mapped_column(CITEXT, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'contact_page'")
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default=text("'new'"))
    owner_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )
    internal_notes: Mapped[str | None] = mapped_column(Text)
    follow_up_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class SignupOtp(Base):
    __tablename__ = "signup_otps"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    mobile: Mapped[str] = mapped_column(String(20), nullable=False)
    email: Mapped[str] = mapped_column(CITEXT, nullable=False)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class PhoneOtp(Base):
    __tablename__ = "phone_otps"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    mobile: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(TSTZ)
    grant_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    grant_expires_at: Mapped[datetime | None] = mapped_column(TSTZ)
    consumed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())


class QuickDemoSession(Base):
    __tablename__ = "quick_demo_sessions"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    mobile: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    max_duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    call_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    upload_attempt: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    auth_exchanged_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())


class TrialClaim(Base):
    __tablename__ = "trial_claims"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    email: Mapped[str] = mapped_column(CITEXT, unique=True, nullable=False)
    mobile: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class Webhook(Base):
    __tablename__ = "webhooks"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    url: Mapped[str] = mapped_column(Text, nullable=False)
    secret: Mapped[str] = mapped_column(Text, nullable=False)
    events: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    description: Mapped[str | None] = mapped_column(Text)
    secret_previous: Mapped[str | None] = mapped_column(Text)
    secret_rotated_at: Mapped[datetime | None] = mapped_column(TSTZ)
    consecutive_failures: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    disabled_at: Mapped[datetime | None] = mapped_column(TSTZ)
    disabled_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class WebhookDelivery(Base):
    __tablename__ = "webhook_deliveries"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    webhook_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("webhooks.id"), nullable=False
    )
    tenant_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True), ForeignKey("tenants.id"))
    call_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    event: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False)
    status_code: Mapped[int | None] = mapped_column(Integer)
    next_retry_at: Mapped[datetime | None] = mapped_column(TSTZ)
    delivery_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    error: Mapped[str | None] = mapped_column(Text)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    actor_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    tenant_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    action: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    ip: Mapped[str | None] = mapped_column(INET)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class PlatformSetting(Base):
    __tablename__ = "platform_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class PlatformBackupRun(Base):
    __tablename__ = "platform_backup_runs"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    policy_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    scheduled_at: Mapped[datetime | None] = mapped_column(TSTZ, unique=True)
    source_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    error_code: Mapped[str | None] = mapped_column(String(48))
    request_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)


class ModuleRelease(Base):
    """A signed FreePBX module zip plus its changelog; global, not tenant-scoped."""

    __tablename__ = "module_releases"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    product: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    version_major: Mapped[int] = mapped_column(Integer, nullable=False)
    version_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    version_patch: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    changelog_html: Mapped[str] = mapped_column(Text, nullable=False)
    changelog_plain: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    channel: Mapped[str] = mapped_column(String(16), nullable=False)
    lab_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    lab_evidence: Mapped[str | None] = mapped_column(Text)
    archive_format: Mapped[str] = mapped_column(String(8), nullable=False, server_default="zip")
    min_issabel_major: Mapped[int | None] = mapped_column(Integer)
    max_issabel_major: Mapped[int | None] = mapped_column(Integer)
    min_freepbx_major: Mapped[int | None] = mapped_column(Integer)
    max_freepbx_major: Mapped[int | None] = mapped_column(Integer)
    min_php_version: Mapped[str | None] = mapped_column(String(16))
    min_from_version: Mapped[str | None] = mapped_column(String(32))
    artifact_key: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    artifact_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    signature_b64: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("product", "version", name="module_releases_product_version_key"),
        CheckConstraint(
            "severity IN ('normal','recommended','critical','security')",
            name="module_releases_severity_check",
        ),
        CheckConstraint("channel IN ('stable','beta')", name="module_releases_channel_check"),
        CheckConstraint(
            "status IN ('draft','published','revoked')", name="module_releases_status_check"
        ),
    )


class JalaseNegarRelease(Base):
    """A verified Jalase-Negar Android APK offered to installed apps; global, not tenant-scoped."""

    __tablename__ = "jalase_negar_releases"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    package_name: Mapped[str] = mapped_column(String(128), nullable=False)
    version_name: Mapped[str] = mapped_column(String(32), nullable=False)
    version_code: Mapped[int] = mapped_column(BigInteger, nullable=False)
    min_sdk: Mapped[int] = mapped_column(Integer, nullable=False)
    abis: Mapped[list[str]] = mapped_column(
        ARRAY(String(32)), nullable=False, server_default=text("'{}'::varchar[]")
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    changelog_html: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    changelog_plain: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    artifact_key: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    artifact_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    signing_cert_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    rollout_percent: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("100")
    )
    min_supported_version_code: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    channel: Mapped[str] = mapped_column(String(8), nullable=False, server_default="stable")
    published_at: Mapped[datetime | None] = mapped_column(TSTZ)
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("version_code", name="jalase_negar_releases_version_code_key"),
        UniqueConstraint("version_name", name="jalase_negar_releases_version_name_key"),
        CheckConstraint(
            "status IN ('draft','published','revoked')", name="jalase_negar_releases_status_check"
        ),
        CheckConstraint(
            "rollout_percent BETWEEN 0 AND 100", name="jalase_negar_releases_rollout_check"
        ),
        CheckConstraint("channel IN ('stable','beta')", name="jalase_negar_releases_channel_check"),
        CheckConstraint(
            "min_supported_version_code >= 0", name="jalase_negar_releases_min_supported_check"
        ),
    )


class JalaseOutputType(Base):
    """A conversion category (e.g. counseling session) the admin offers in the Jalase-Negar app."""

    __tablename__ = "jalase_output_types"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    title_fa: Mapped[str] = mapped_column(String(120), nullable=False)
    description_fa: Mapped[str] = mapped_column(String(500), nullable=False, server_default="")
    menu_label_fa: Mapped[str] = mapped_column(String(60), nullable=False)
    icon: Mapped[str] = mapped_column(String(40), nullable=False, server_default="sparkles")
    thumbnail_media_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("help_media.id", ondelete="SET NULL")
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="100")
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="draft")
    builtin: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','published','archived')", name="jalase_output_types_status_check"
        ),
    )


class JalaseOutputTypeVersion(Base):
    """One prompt version of an output type; a published version is never edited."""

    __tablename__ = "jalase_output_type_versions"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    output_type_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("jalase_output_types.id", ondelete="CASCADE"),
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False, server_default="draft")
    mode: Mapped[str] = mapped_column(String(16), nullable=False, server_default="summarize")
    map_instruction: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    input_fields: Mapped[Any] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    llm_provider: Mapped[str | None] = mapped_column(String(40))
    llm_model: Mapped[str | None] = mapped_column(String(120))
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        CheckConstraint("version >= 1", name="jalase_output_type_versions_number_check"),
        CheckConstraint(
            "state IN ('draft','published','superseded')",
            name="jalase_output_type_versions_state_check",
        ),
        CheckConstraint(
            "mode IN ('summarize','transform')", name="jalase_output_type_versions_mode_check"
        ),
    )


class JalaseNegarDesktopBuild(Base):
    """A Windows or macOS installer offered on the public download dialog; global."""

    __tablename__ = "jalase_negar_desktop_builds"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    platform: Mapped[str] = mapped_column(String(8), nullable=False)
    version_name: Mapped[str] = mapped_column(String(32), nullable=False)
    file_name: Mapped[str] = mapped_column(String(128), nullable=False)
    artifact_key: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    artifact_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "platform IN ('windows','macos')", name="jalase_negar_desktop_builds_platform_check"
        ),
    )


class MlModelRelease(Base):
    """A global ML artifact in `ml-models/`, never copied into a tenant database."""

    __tablename__ = "ml_model_releases"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    channel: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    artifact_key: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    dim: Mapped[int | None] = mapped_column(Integer)
    sample_rate: Mapped[int | None] = mapped_column(Integer)
    metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    dataset_manifest_hash: Mapped[str | None] = mapped_column(String(128))
    training_run_id: Mapped[str | None] = mapped_column(String(128))
    signature: Mapped[str | None] = mapped_column(Text)
    rollout_percent: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    pinned: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    published_by_key: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    ready_at: Mapped[datetime | None] = mapped_column(TSTZ)
    promoted_at: Mapped[datetime | None] = mapped_column(TSTZ)
    superseded_at: Mapped[datetime | None] = mapped_column(TSTZ)
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    deleted_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        UniqueConstraint("kind", "version", name="ml_model_releases_kind_version_key"),
        CheckConstraint("channel IN ('latest','champion')", name="ml_model_releases_channel_check"),
        CheckConstraint(
            "status IN ('uploading','ready','revoked','deleted')",
            name="ml_model_releases_status_check",
        ),
        CheckConstraint(
            "rollout_percent BETWEEN 0 AND 100", name="ml_model_releases_rollout_check"
        ),
    )


class ModuleInstallation(Base):
    """One FreePBX host running the module, refreshed on every update check."""

    __tablename__ = "module_installations"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    api_key_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("api_keys.id", ondelete="SET NULL")
    )
    product: Mapped[str] = mapped_column(String(64), nullable=False)
    host_uuid: Mapped[str] = mapped_column(String(64), nullable=False)
    hostname: Mapped[str | None] = mapped_column(String(255))
    issabel_version: Mapped[str | None] = mapped_column(String(64))
    framework_version: Mapped[str | None] = mapped_column(String(64))
    php_web_version: Mapped[str | None] = mapped_column(String(32))
    freepbx_version: Mapped[str | None] = mapped_column(String(64))
    php_version: Mapped[str | None] = mapped_column(String(32))
    module_version: Mapped[str] = mapped_column(String(32), nullable=False)
    service_status: Mapped[str | None] = mapped_column(String(32))
    last_seen_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    last_update_status: Mapped[str | None] = mapped_column(String(16))
    last_update_error: Mapped[str | None] = mapped_column(Text)
    last_update_at: Mapped[datetime | None] = mapped_column(TSTZ)
    last_error_code: Mapped[str | None] = mapped_column(String(40))
    asterisk_version: Mapped[str | None] = mapped_column(String(64))
    os_name: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "product", "host_uuid", name="module_installations_host_key"),
    )


class ModuleUpdateEvent(Base):
    __tablename__ = "module_update_events"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    installation_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("module_installations.id", ondelete="CASCADE"),
        nullable=False,
    )
    release_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("module_releases.id", ondelete="SET NULL")
    )
    from_version: Mapped[str | None] = mapped_column(String(32))
    to_version: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('started','succeeded','failed','rolled_back')",
            name="module_update_events_status_check",
        ),
    )


class TenantDatabaseRegistry(Base):
    __tablename__ = "tenant_database_registry"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), primary_key=True
    )
    database_name: Mapped[str] = mapped_column(String(63), unique=True, nullable=False)
    runtime_role: Mapped[str] = mapped_column(String(63), unique=True, nullable=False)
    encrypted_dsn: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    schema_revision: Mapped[str | None] = mapped_column(String(128))
    graph_name: Mapped[str] = mapped_column(
        String(63), nullable=False, server_default=text("'tenant_graph'")
    )
    last_health_at: Mapped[datetime | None] = mapped_column(TSTZ)
    activated_at: Mapped[datetime | None] = mapped_column(TSTZ)
    quarantine_until: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('provisioning','ready','maintenance','quarantined','failed')",
            name="tenant_database_registry_status_check",
        ),
    )


class TenantProvisioningJob(Base):
    __tablename__ = "tenant_provisioning_jobs"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'")
    )
    step: Mapped[str] = mapped_column(String(64), nullable=False, server_default=text("'pending'"))
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    error_code: Mapped[str | None] = mapped_column(String(48))
    error_detail: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(TSTZ)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','running','retryable','failed','succeeded')",
            name="tenant_provisioning_jobs_status_check",
        ),
        Index("idx_tenant_provisioning_claim", "status", "created_at"),
    )


class TenantDataMigration(Base):
    __tablename__ = "tenant_data_migrations"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'")
    )
    phase: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'prechecking'")
    )
    manifest: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    checkpoint: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    error_code: Mapped[str | None] = mapped_column(String(48))
    error_detail: Mapped[str | None] = mapped_column(Text)
    source_locked_at: Mapped[datetime | None] = mapped_column(TSTZ)
    cutover_at: Mapped[datetime | None] = mapped_column(TSTZ)
    rollback_until: Mapped[datetime | None] = mapped_column(TSTZ)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", name="tenant_data_migrations_tenant_key"),
        Index("idx_tenant_data_migrations_status", "status", "created_at"),
    )


class IdentityProjectionOutbox(Base):
    __tablename__ = "identity_projection_outbox"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    operation: Mapped[str] = mapped_column(String(16), nullable=False)
    version: Mapped[int] = mapped_column(BigInteger, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    available_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    applied_at: Mapped[datetime | None] = mapped_column(TSTZ)
    error_detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "operation IN ('upsert','delete')", name="identity_projection_operation_check"
        ),
        UniqueConstraint("tenant_id", "user_id", "version", name="identity_projection_version_key"),
        Index("idx_identity_projection_pending", "applied_at", "available_at", "created_at"),
    )


class TenantBackup(Base):
    __tablename__ = "tenant_backups"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, server_default=text("'running'")
    )
    object_key: Mapped[str | None] = mapped_column(Text)
    checksum_sha256: Mapped[str | None] = mapped_column(String(64))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    schema_revision: Mapped[str | None] = mapped_column(String(128))
    error_code: Mapped[str | None] = mapped_column(String(48))
    error_detail: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    expires_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        CheckConstraint(
            "status IN ('requested','running','succeeded','failed','expired')",
            name="tenant_backups_status_check",
        ),
        Index("idx_tenant_backups_tenant_started", "tenant_id", "started_at"),
    )


class TenantRestore(Base):
    """An admin-requested restore of one tenant database from a verified backup."""

    __tablename__ = "tenant_restores"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    backup_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenant_backups.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, server_default=text("'requested'")
    )
    staging_database: Mapped[str | None] = mapped_column(String(63))
    previous_database: Mapped[str | None] = mapped_column(String(63))
    verification: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    checkpoint: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    error_code: Mapped[str | None] = mapped_column(String(48))
    error_detail: Mapped[str | None] = mapped_column(Text)
    requested_by: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    applied_by: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    applied_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        CheckConstraint(
            "status IN ('requested','staging','staged','apply_requested','applying',"
            "'applied','failed','cancelled')",
            name="tenant_restores_status_check",
        ),
        Index("idx_tenant_restores_tenant_created", "tenant_id", "created_at"),
    )


class IdentityProjectionState(Base):
    __tablename__ = "identity_projection_state"

    tenant_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    version: Mapped[int] = mapped_column(BigInteger, nullable=False)
    applied_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class ScheduledReport(Base):
    __tablename__ = "scheduled_reports"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    schedule_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    interval_hours: Mapped[int | None] = mapped_column(Integer)
    fixed_hours: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=False, default=list)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    retry_base_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    # Messenger delivery options: {channels, formats, send_on, send_hour, digest_on_failure}.
    delivery: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    window_start: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    next_run_at: Mapped[datetime | None] = mapped_column(TSTZ)
    archived_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    __table_args__ = (
        CheckConstraint(
            "schedule_mode IN ('interval','fixed')", name="scheduled_reports_mode_check"
        ),
        CheckConstraint(
            "(schedule_mode = 'interval' AND interval_hours IS NOT NULL AND interval_hours "
            "BETWEEN 1 AND 8760 AND cardinality(fixed_hours) = 0) OR (schedule_mode = "
            "'fixed' AND interval_hours IS NULL AND cardinality(fixed_hours) BETWEEN 1 "
            "AND 24 AND 0 <= ALL(fixed_hours) AND 23 >= ALL(fixed_hours))",
            name="scheduled_reports_schedule_check",
        ),
        CheckConstraint(
            "max_retries BETWEEN 0 AND 3 AND retry_base_minutes BETWEEN 1 AND 60",
            name="scheduled_reports_retry_policy_check",
        ),
        Index("idx_scheduled_reports_due", "tenant_id", "next_run_at"),
    )


class ScheduledReportRun(Base):
    __tablename__ = "scheduled_report_runs"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    report_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("scheduled_reports.id"), nullable=False
    )
    requested_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    usage_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("assistant_usage.id", ondelete="SET NULL")
    )
    trigger: Mapped[str] = mapped_column(String(16), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    title: Mapped[str | None] = mapped_column(String(200))
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    from_date: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    to_date: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    timezone: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    retry_base_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    next_attempt_at: Mapped[datetime | None] = mapped_column(TSTZ)
    memory_snapshot: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    content: Mapped[str | None] = mapped_column(Text)
    charts: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    sources: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    coverage: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    model: Mapped[str | None] = mapped_column(Text)
    error_code: Mapped[str | None] = mapped_column(String(80))
    error_detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(TSTZ)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "report_id",
            "idempotency_key",
            name="scheduled_report_runs_idempotency_key",
        ),
        CheckConstraint(
            "status IN ('queued','running','succeeded','failed')",
            name="scheduled_report_runs_status_check",
        ),
        CheckConstraint(
            "trigger IN ('scheduled','manual')",
            name="scheduled_report_runs_trigger_check",
        ),
        CheckConstraint("from_date < to_date", name="scheduled_report_runs_window_check"),
        CheckConstraint(
            "attempt_count >= 0 AND max_retries BETWEEN 0 AND 3 AND retry_base_minutes "
            "BETWEEN 1 AND 60",
            name="scheduled_report_runs_retry_policy_check",
        ),
        Index("idx_scheduled_report_runs_archive", "tenant_id", "created_at"),
        Index(
            "idx_scheduled_report_runs_active",
            "report_id",
            unique=True,
            postgresql_where=text("status IN ('queued','running')"),
        ),
    )


class MessengerBot(Base):
    """A bot token for one platform. Control database only; `tenant_id` NULL is the default bot.

    The token itself is sealed with the platform secrets key. It is never indexed: webhook traffic
    is keyed on `external_id`, which is what the platform's `getMe` reported.
    """

    __tablename__ = "messenger_bots"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE")
    )
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    external_id: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str | None] = mapped_column(String(120))
    token_secret: Mapped[str] = mapped_column(Text, nullable=False)
    token_hint: Mapped[str | None] = mapped_column(String(8))
    webhook_secret: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'active'"))
    # Consecutive token rejections. Shared by the API and both workers, because a per-process count
    # would mean three failures per process before anything is disabled.
    auth_failures: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    created_by: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "platform IN ('telegram','bale','rubika','eitaa','soroush')",
            name="messenger_bots_platform_check",
        ),
        CheckConstraint("status IN ('active','disabled')", name="messenger_bots_status_check"),
        UniqueConstraint("platform", "external_id", name="messenger_bots_external_key"),
        Index(
            "idx_messenger_bots_default",
            "platform",
            unique=True,
            postgresql_where=text("tenant_id IS NULL AND status = 'active'"),
        ),
        Index("idx_messenger_bots_tenant", "tenant_id", "platform"),
    )


class MessengerLink(Base):
    """Cross-tenant routing index for an inbound update. Control database only."""

    __tablename__ = "messenger_links"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    bot_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("messenger_bots.id", ondelete="CASCADE"), nullable=False
    )
    chat_id: Mapped[str] = mapped_column(String(64), nullable=False)
    chat_type: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'linked'"))
    linked_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        CheckConstraint(
            "platform IN ('telegram','bale','rubika','eitaa','soroush')",
            name="messenger_links_platform_check",
        ),
        CheckConstraint(
            "chat_type IN ('private','group','channel')", name="messenger_links_chat_type_check"
        ),
        CheckConstraint("status IN ('linked','revoked')", name="messenger_links_status_check"),
        Index(
            "idx_messenger_links_chat",
            "platform",
            "bot_id",
            "chat_id",
            unique=True,
            postgresql_where=text("status = 'linked'"),
        ),
        Index("idx_messenger_links_user", "tenant_id", "user_id"),
    )


class MessengerPairCode(Base):
    """One-time code redeemed by `/start <code>`. Only the hash is stored."""

    __tablename__ = "messenger_pair_codes"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    bot_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("messenger_bots.id", ondelete="CASCADE")
    )
    code_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(TSTZ)
    chat_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())

    __table_args__ = (Index("idx_messenger_pair_codes_user", "user_id", "created_at"),)


class MessengerUpdate(Base):
    """Inbound dedupe ledger: a platform redelivers an update on any non-2xx response."""

    __tablename__ = "messenger_updates"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE")
    )
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    bot_key: Mapped[str] = mapped_column(String(120), nullable=False)
    update_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'processing'")
    )
    error_code: Mapped[str | None] = mapped_column(String(80))
    received_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "status IN ('processing','answered','ignored','failed','cancelled')",
            name="messenger_updates_status_check",
        ),
        UniqueConstraint("platform", "bot_key", "update_id", name="messenger_updates_key"),
        Index("idx_messenger_updates_received", "received_at"),
    )


class MessengerBotRegistration(Base):
    """Tenant-visible mirror of a bot. Holds no secret: the token stays in the control database."""

    __tablename__ = "messenger_bot_registrations"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    control_bot_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    external_id: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str | None] = mapped_column(String(120))
    token_hint: Mapped[str | None] = mapped_column(String(8))
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'active'"))
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "status IN ('active','disabled')", name="messenger_bot_registrations_status"
        ),
        UniqueConstraint(
            "tenant_id", "platform", "external_id", name="messenger_bot_registrations_key"
        ),
    )


class MessengerChatLink(Base):
    """Canonical, tenant-visible link row for a chat (the control copy is only a routing index)."""

    __tablename__ = "messenger_chat_links"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    control_link_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    chat_id: Mapped[str] = mapped_column(String(64), nullable=False)
    chat_type: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'linked'"))
    linked_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)

    __table_args__ = (
        CheckConstraint(
            "chat_type IN ('private','group','channel')", name="messenger_chat_links_chat_type"
        ),
        CheckConstraint("status IN ('linked','revoked')", name="messenger_chat_links_status"),
        Index(
            "idx_messenger_chat_links_chat",
            "tenant_id",
            "platform",
            "chat_id",
            unique=True,
            postgresql_where=text("status = 'linked'"),
        ),
    )


class ScheduledReportDelivery(Base):
    """One row per (run, platform, chat, format). The unique index is the send-once claim."""

    __tablename__ = "scheduled_report_deliveries"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("scheduled_report_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    report_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("scheduled_reports.id", ondelete="CASCADE"), nullable=False
    )
    destination: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    chat_id: Mapped[str] = mapped_column(String(64), nullable=False)
    chat_type: Mapped[str] = mapped_column(String(16), nullable=False)
    recipient_label: Mapped[str | None] = mapped_column(String(200))
    format: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'pending'")
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    next_attempt_at: Mapped[datetime | None] = mapped_column(TSTZ)
    provider_message_id: Mapped[str | None] = mapped_column(String(128))
    file_id: Mapped[str | None] = mapped_column(String(256))
    error_code: Mapped[str | None] = mapped_column(String(80))
    error_detail: Mapped[str | None] = mapped_column(Text)
    sent_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "format IN ('pdf','markdown','xlsx')", name="scheduled_report_deliveries_format"
        ),
        CheckConstraint(
            "status IN ('pending','sending','sent','failed','skipped')",
            name="scheduled_report_deliveries_status",
        ),
        Index(
            "idx_scheduled_report_deliveries_dedupe",
            "run_id",
            "platform",
            "chat_id",
            "format",
            unique=True,
        ),
        Index(
            "idx_scheduled_report_deliveries_due",
            "tenant_id",
            "status",
            "next_attempt_at",
        ),
    )


TENANT_TABLES: tuple[str, ...] = (
    "users",
    "api_keys",
    "audio_objects",
    "calls",
    "call_operator_assignments",
    "contacts",
    "utterances",
    "transcripts",
    "analysis_runs",
    "analysis_steps",
    "call_insights",
    "sales_insights",
    "teams",
    "team_memberships",
    "kpi_configurations",
    "kpi_goals",
    "crm_outcomes",
    "operator_score_rubrics",
    "operator_call_scores",
    "operator_call_coachings",
    "chat_conversations",
    "chat_messages",
    "assistant_runs",
    "assistant_run_events",
    "organization_memories",
    "scheduled_reports",
    "scheduled_report_runs",
    "assistant_tool_runs",
    "transcript_chunks",
    "call_knowledge",
    "follow_up_tasks",
    "follow_up_task_events",
    "jobs",
    "job_outbox",
    "processing_events",
    "ledger_entries",
    "credit_reservations",
    "tenant_balance_cache",
    "subscriptions",
    "subscription_extras",
    "subscription_changes",
    "orders",
    "order_items",
    "payment_attempts",
    "invoices",
    "refunds",
    "credit_grants",
    "reservation_allocations",
    "assistant_usage",
    "installation_requests",
    "trial_claims",
    "webhooks",
    "webhook_deliveries",
    "messenger_bot_registrations",
    "messenger_chat_links",
    "scheduled_report_deliveries",
)


class HelpCategory(Base):
    """Help-center grouping; global (no tenant), edited by staff in the admin panel."""

    __tablename__ = "help_categories"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    slug: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class HelpArticle(Base):
    """A help article or error explanation. `body_html` is allowlist-sanitised on write."""

    __tablename__ = "help_articles"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    category_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("help_categories.id", ondelete="SET NULL")
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    thumbnail_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("help_media.id", ondelete="SET NULL")
    )

    summary: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    body_html: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    body_plain: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    kind: Mapped[str] = mapped_column(String(16), nullable=False, server_default="article")
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="draft")
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    published_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)

    @property
    def thumbnail_url(self) -> str | None:
        return f"/v1/help/media/{self.thumbnail_id}" if self.thumbnail_id else None


class HelpErrorCode(Base):
    """Maps a stable error code (SS-UPL-0401, unauthorized, ...) to its help article."""

    __tablename__ = "help_error_codes"

    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    article_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("help_articles.id", ondelete="SET NULL")
    )
    source: Mapped[str] = mapped_column(String(16), nullable=False, server_default="module")
    severity: Mapped[str] = mapped_column(String(16), nullable=False, server_default="error")
    title: Mapped[str] = mapped_column(String(250), nullable=False, server_default="")
    quick_action: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class HelpMedia(Base):
    """An uploaded image or video used by help articles; bytes live in object storage."""

    __tablename__ = "help_media"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    object_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    alt: Mapped[str] = mapped_column(String(300), nullable=False, server_default="")
    created_by: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class ModuleDiagnostic(Base):
    """A doctor report sent by a FreePBX host; the last few per installation are kept."""

    __tablename__ = "module_diagnostics"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    installation_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("module_installations.id", ondelete="CASCADE"),
        nullable=False,
    )
    module_version: Mapped[str] = mapped_column(String(32), nullable=False)
    ok: Mapped[bool] = mapped_column(Boolean, nullable=False)
    failed_checks: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    report: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class NotificationLog(Base):
    __tablename__ = "notification_log"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    subscription_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    period_key: Mapped[str] = mapped_column(String(64), nullable=False)
    channel: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'email'"))
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'pending'")
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(TSTZ)
    __table_args__ = (
        UniqueConstraint(
            "subscription_id", "kind", "period_key", "channel", name="notification_log_once"
        ),
    )


class OrganizationBackupSettings(Base):
    __tablename__ = "organization_backup_settings"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), primary_key=True
    )
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    cadence: Mapped[str] = mapped_column(Text, nullable=False, default="daily")
    local_time: Mapped[str] = mapped_column(String(5), nullable=False, default="02:00")
    weekday: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=5)
    destination: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    ftp_secret: Mapped[str | None] = mapped_column(Text)
    recovery_secret: Mapped[str | None] = mapped_column(Text)
    next_run_at: Mapped[datetime | None] = mapped_column(TSTZ)


class OrganizationDataRun(Base):
    __tablename__ = "organization_data_runs"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    actor_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    phase: Mapped[str] = mapped_column(String(16), nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    transfer_state: Mapped[str | None] = mapped_column(String(16))
    transfer_attempts: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    options: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    secret: Mapped[str | None] = mapped_column(Text)
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    checksum: Mapped[str | None] = mapped_column(String(64))
    error_code: Mapped[str | None] = mapped_column(Text)
    due_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TSTZ)


class OrganizationImportReceipt(Base):
    __tablename__ = "organization_import_receipts"

    run_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


EXPORT_KINDS = ("calls", "meetings", "reports")
EXPORT_STATUSES = ("queued", "running", "succeeded", "failed", "canceled", "expired")


class ExportJob(Base):
    """A durable, user-requested data extraction; artifacts live in object storage."""

    __tablename__ = "export_jobs"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    requested_by: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    format: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'zip'"))
    filters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    options: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'queued'"))
    progress_done: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    progress_total: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    item_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    object_key: Mapped[str | None] = mapped_column(Text)
    filename: Mapped[str | None] = mapped_column(Text)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_detail: Mapped[str | None] = mapped_column(Text)
    issues: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    cancel_requested_at: Mapped[datetime | None] = mapped_column(TSTZ)
    heartbeat_at: Mapped[datetime | None] = mapped_column(TSTZ)
    started_at: Mapped[datetime | None] = mapped_column(TSTZ)
    finished_at: Mapped[datetime | None] = mapped_column(TSTZ)
    expires_at: Mapped[datetime | None] = mapped_column(TSTZ)
    created_at: Mapped[datetime] = mapped_column(TSTZ, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        TSTZ, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint(f"kind IN {EXPORT_KINDS}", name="export_jobs_kind_check"),
        CheckConstraint(
            "format IN ('zip','pdf','xlsx','md','csv','json')", name="export_jobs_format_check"
        ),
        CheckConstraint(f"status IN {EXPORT_STATUSES}", name="export_jobs_status_check"),
        CheckConstraint(
            "progress_done >= 0 AND progress_total >= 0 AND item_count >= 0",
            name="export_jobs_progress_check",
        ),
        UniqueConstraint(
            "tenant_id", "requested_by", "idempotency_key", name="export_jobs_idempotency_key"
        ),
        Index("idx_export_jobs_tenant_created", "tenant_id", text("created_at DESC")),
        Index(
            "idx_export_jobs_active",
            "status",
            "created_at",
            postgresql_where=text("status IN ('queued','running')"),
        ),
        Index(
            "idx_export_jobs_expiry",
            "expires_at",
            postgresql_where=text("expires_at IS NOT NULL"),
        ),
    )


class JalasePushSettings(Base):
    __tablename__ = "jalase_push_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean)
    project: Mapped[str] = mapped_column(Text)
    credentials: Mapped[str | None] = mapped_column(Text)


class JalasePushInstallation(Base):
    __tablename__ = "jalase_push_installations"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    secret_hash: Mapped[str] = mapped_column(Text)
    token_hash: Mapped[str] = mapped_column(Text, unique=True)
    token: Mapped[str] = mapped_column(Text)
    mobile_key_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("api_keys.id", ondelete="SET NULL"), index=True
    )
    version: Mapped[str] = mapped_column(Text)
    channel: Mapped[str] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean)
    invalidated: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    seen_at: Mapped[datetime] = mapped_column(TSTZ)


class JalasePushCampaign(Base):
    __tablename__ = "jalase_push_campaigns"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    actor_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    scheduled_at: Mapped[datetime] = mapped_column(TSTZ, index=True)
    expires_at: Mapped[datetime] = mapped_column(TSTZ)
    started_at: Mapped[datetime | None] = mapped_column(TSTZ)
    cancelled_at: Mapped[datetime | None] = mapped_column(TSTZ)


class JalasePushDelivery(Base):
    __tablename__ = "jalase_push_deliveries"

    campaign_id: Mapped[UUID] = mapped_column(
        ForeignKey("jalase_push_campaigns.id", ondelete="CASCADE"), primary_key=True
    )
    installation_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    state: Mapped[str] = mapped_column(Text)
    next_at: Mapped[datetime] = mapped_column(TSTZ)
    attempts: Mapped[int] = mapped_column(Integer)
    error: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (Index("ix_jalase_push_deliveries_ready", "state", "next_at"),)


class JalaseAchievement(Base):
    """An admin-managed badge: reaching `threshold` of `metric` earns it and some gift tokens."""

    __tablename__ = "jalase_achievements"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    title_fa: Mapped[str] = mapped_column(Text, nullable=False)
    description_fa: Mapped[str] = mapped_column(Text, nullable=False)
    metric: Mapped[str] = mapped_column(String(24), nullable=False)
    threshold: Mapped[int] = mapped_column(Integer, nullable=False)
    reward_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class JalaseEarnedAchievement(Base):
    __tablename__ = "jalase_earned_achievements"
    __table_args__ = (UniqueConstraint("tenant_id", "achievement_code"),)

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    achievement_code: Mapped[str] = mapped_column(String(48), nullable=False)
    reward_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    earned_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    notified_at: Mapped[datetime | None] = mapped_column(TSTZ)


class JalaseXpEvent(Base):
    """One meeting or finished document that counts toward XP; written once, never removed."""

    __tablename__ = "jalase_xp_events"
    __table_args__ = (UniqueConstraint("tenant_id", "kind", "ref_id"),)

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    ref_id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class JalaseInviteCode(Base):
    __tablename__ = "jalase_invite_codes"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    code: Mapped[str] = mapped_column(String(12), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class JalaseInviteRedemption(Base):
    """One friend invite: each invitee can be invited once, and both sides get gift tokens."""

    __tablename__ = "jalase_invite_redemptions"

    invitee_tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    inviter_tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    reward_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    invitee_granted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    inviter_granted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    redeemed_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)


class JalaseAccountLink(Base):
    """A personal account's key into a SedaSanj organization (control database only)."""

    __tablename__ = "jalase_account_links"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    personal_tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    personal_user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    org_tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    org_user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    org_api_key_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("api_keys.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(12), nullable=False, server_default=text("'active'"))
    linked_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(TSTZ)


class StoreSku(Base):
    """A Cafe Bazaar / Myket product id sold as a Jalase-Negar plan month or token pack."""

    __tablename__ = "store_skus"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    store: Mapped[str] = mapped_column(String(12), nullable=False)
    sku: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    plan_code: Mapped[str | None] = mapped_column(String(32))
    package_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("token_packages.id")
    )
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class StorePurchase(Base):
    """One verified store purchase; the unique token hash stops a purchase being used twice."""

    __tablename__ = "store_purchases"

    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    store: Mapped[str] = mapped_column(String(12), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    sku: Mapped[str] = mapped_column(String(64), nullable=False)
    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    order_id: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True))
    state: Mapped[str] = mapped_column(String(12), nullable=False, server_default=text("'pending'"))
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now(), nullable=False)
    granted_at: Mapped[datetime | None] = mapped_column(TSTZ)


class JalaseMenuHidden(Base):
    __tablename__ = "jalase_menu_hidden"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    output_type_code: Mapped[str] = mapped_column(String(40), primary_key=True)


class SocialAuthFlow(Base):
    __tablename__ = "social_auth_flows"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    provider: Mapped[str] = mapped_column(String(16))
    surface: Mapped[str] = mapped_column(String(16))
    proof: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(TSTZ, index=True)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB)


class SocialAuthLink(Base):
    __tablename__ = "social_auth_links"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True)
    provider: Mapped[str] = mapped_column(String(16))
    realm: Mapped[str] = mapped_column(String(16))
    subject: Mapped[str] = mapped_column(Text)
    user_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    staff_id: Mapped[UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("staff_users.id", ondelete="CASCADE")
    )
    created_at: Mapped[datetime] = mapped_column(TSTZ, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("provider", "realm", "subject"),
        UniqueConstraint("provider", "user_id"),
        UniqueConstraint("provider", "staff_id"),
        CheckConstraint(
            "(realm = 'staff' AND staff_id IS NOT NULL AND user_id IS NULL) OR "
            "(realm IN ('sedasanj','jalase_negar') AND user_id IS NOT NULL AND staff_id IS NULL)",
            name="social_auth_link_owner",
        ),
    )
