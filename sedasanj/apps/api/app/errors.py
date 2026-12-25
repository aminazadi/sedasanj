import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.db import TenantDatabaseUnavailable

# A 500 used to leave no trace at all: Starlette routes unhandled errors to the
# handler below and nothing logged them, so production incidents were
# undiagnosable and the client (the FreePBX module) retried the poison pill.
logger = logging.getLogger(__name__)

ERROR_STATUS: dict[str, int] = {
    "social_auth_unavailable": 503,
    "social_auth_expired": 400,
    "social_auth_conflict": 409,
    "social_auth_email": 422,
    "request_too_large": status.HTTP_413_CONTENT_TOO_LARGE,
    "jalase_signup_disabled": status.HTTP_403_FORBIDDEN,
    "bulk_action_too_large": 422,
    "sms_template_missing": 422,
    "invite_disabled": status.HTTP_403_FORBIDDEN,
    "link_invalid_target": 422,
    "link_already_exists": status.HTTP_409_CONFLICT,
    "link_not_found": status.HTTP_404_NOT_FOUND,
    "import_document_purged": status.HTTP_422_UNPROCESSABLE_ENTITY,
    "account_delete_mismatch": status.HTTP_403_FORBIDDEN,
    "plan_not_found": status.HTTP_404_NOT_FOUND,
    "store_purchase_invalid": 422,
    "store_purchase_already_used": status.HTTP_409_CONFLICT,
    "store_purchase_processing": status.HTTP_409_CONFLICT,
    "store_verify_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "payment_store_only": 422,
    "invite_invalid": 422,
    "invite_not_allowed": status.HTTP_409_CONFLICT,
    "site_scripts_invalid": 422,
    "primary_admin_protected": status.HTTP_403_FORBIDDEN,
    "panel_access_denied": status.HTTP_403_FORBIDDEN,
    "member_account_email_unavailable": 503,
    "member_account_link_invalid": 400,
    "login_mobile_ambiguous": status.HTTP_409_CONFLICT,
    "password_change_mobile_required": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "password_change_verification_required": status.HTTP_400_BAD_REQUEST,
    "password_change_totp_required": status.HTTP_400_BAD_REQUEST,
    "mobile_change_verification_required": status.HTTP_400_BAD_REQUEST,
    "current_password_invalid": status.HTTP_400_BAD_REQUEST,
    "org_archive_invalid": 422,
    "org_archive_too_large": 413,
    "org_archive_mapping": 422,
    "org_archive_review_changed": 409,
    "org_archive_unavailable": 503,
    "org_backup_destination": 422,
    "org_backup_ftp_failed": 502,
    "export_not_found": status.HTTP_404_NOT_FOUND,
    "export_not_ready": status.HTTP_409_CONFLICT,
    "export_empty": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "export_quota_exceeded": status.HTTP_429_TOO_MANY_REQUESTS,
    "export_unsupported_format": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "export_storage_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "export_canceled": status.HTTP_409_CONFLICT,
    "ml_model_not_found": status.HTTP_404_NOT_FOUND,
    "ml_model_checksum_mismatch": 422,
    "ml_model_invalid": 422,
    "ml_model_version_conflict": status.HTTP_409_CONFLICT,
    "ml_publish_forbidden": status.HTTP_403_FORBIDDEN,
    "jalase_negar_release_not_found": status.HTTP_404_NOT_FOUND,
    "jalase_push_invalid": 422,
    "jalase_push_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "jalase_push_token_expired": status.HTTP_409_CONFLICT,
    "jalase_push_installation": status.HTTP_403_FORBIDDEN,
    "meeting_not_found": status.HTTP_404_NOT_FOUND,
    "output_type_not_found": status.HTTP_404_NOT_FOUND,
    "scheduled_report_link_unavailable": status.HTTP_404_NOT_FOUND,
    "document_not_found": status.HTTP_404_NOT_FOUND,
    "document_input_invalid": status.HTTP_422_UNPROCESSABLE_ENTITY,
    "document_generation_failed": status.HTTP_502_BAD_GATEWAY,
    "output_type_code_taken": status.HTTP_409_CONFLICT,
    "output_type_builtin_locked": status.HTTP_409_CONFLICT,
    "output_type_invalid": status.HTTP_422_UNPROCESSABLE_ENTITY,
    "output_type_icon_invalid": status.HTTP_422_UNPROCESSABLE_ENTITY,
    "output_type_not_publishable": status.HTTP_422_UNPROCESSABLE_ENTITY,
    "meeting_closed": status.HTTP_409_CONFLICT,
    "meeting_audio_upgrade_required": status.HTTP_409_CONFLICT,
    "meeting_chunk_conflict": status.HTTP_409_CONFLICT,
    "meeting_incomplete_chunks": status.HTTP_409_CONFLICT,
    "meeting_audio_storage_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "meeting_chunk_too_large": status.HTTP_413_CONTENT_TOO_LARGE,
    "meeting_chunk_invalid_audio": 422,
    "meeting_token_limit": status.HTTP_409_CONFLICT,
    "meeting_pairing_invalid": status.HTTP_400_BAD_REQUEST,
    "aiservice_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "aiservice_diarize_failed": status.HTTP_502_BAD_GATEWAY,
    "aiservice_logs_unconfigured": status.HTTP_409_CONFLICT,
    "aiservice_logs_unauthorized": status.HTTP_502_BAD_GATEWAY,
    "aiservice_logs_unsupported": status.HTTP_502_BAD_GATEWAY,
    "aiservice_logs_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "logs_source_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "logs_source_invalid": status.HTTP_422_UNPROCESSABLE_ENTITY,
    "logs_query_invalid": status.HTTP_422_UNPROCESSABLE_ENTITY,
    "meeting_audio_missing": status.HTTP_404_NOT_FOUND,
    "meeting_asr_failed": status.HTTP_502_BAD_GATEWAY,
    "meeting_diarization_failed": status.HTTP_502_BAD_GATEWAY,
    "meeting_minutes_failed": status.HTTP_502_BAD_GATEWAY,
    "contact_summary_disabled": status.HTTP_409_CONFLICT,
    "contact_summary_failed": status.HTTP_502_BAD_GATEWAY,
    "invalid_phone": status.HTTP_422_UNPROCESSABLE_ENTITY,
    "meeting_transcript_missing": status.HTTP_409_CONFLICT,
    "meeting_transcript_invalid": 422,
    "speaker_profile_not_found": status.HTTP_404_NOT_FOUND,
    "speaker_profile_conflict": status.HTTP_409_CONFLICT,
    "speaker_profile_limit": status.HTTP_409_CONFLICT,
    "speaker_consent_required": 422,
    "speaker_voiceprint_invalid": 422,
    "speaker_storage_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "tenant_instructions_too_long": 422,
    "apk_invalid": 422,
    "apk_inspection_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "release_version_conflict": status.HTTP_409_CONFLICT,
    "release_file_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "update_checksum_mismatch": 422,
    "update_downgrade_rejected": 422,
    "update_install_blocked": 422,
    "task_version_conflict": 409,
    "task_assignee_invalid": 422,
    "unauthorized": status.HTTP_401_UNAUTHORIZED,
    "forbidden": status.HTTP_403_FORBIDDEN,
    "insufficient_credit": status.HTTP_402_PAYMENT_REQUIRED,
    "quota_exceeded": status.HTTP_402_PAYMENT_REQUIRED,
    "storage_quota_exceeded": status.HTTP_402_PAYMENT_REQUIRED,
    "storage_plan_conflict": status.HTTP_409_CONFLICT,
    "storage_accounting_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "token_quota_exceeded": status.HTTP_402_PAYMENT_REQUIRED,
    "subscription_inactive": status.HTTP_402_PAYMENT_REQUIRED,
    "tenant_suspended": status.HTTP_403_FORBIDDEN,
    "api_key_scope_denied": status.HTTP_403_FORBIDDEN,
    "api_key_expired": status.HTTP_401_UNAUTHORIZED,
    "ip_not_allowed": status.HTTP_403_FORBIDDEN,
    "conflict_idempotency": status.HTTP_409_CONFLICT,
    "unsupported_audio": status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    "unsupported_archive": status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    "archive_password_required": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "archive_password_invalid": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "archive_unsafe": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "archive_too_large": status.HTTP_413_CONTENT_TOO_LARGE,
    "asr_no_speech": 422,
    "call_asr_settings_invalid": 422,
    "call_retranscription_busy": 409,
    "not_found": status.HTTP_404_NOT_FOUND,
    "rate_limited": status.HTTP_429_TOO_MANY_REQUESTS,
    "negin_sms_provider_error": status.HTTP_502_BAD_GATEWAY,
    "sms_provider_error": status.HTTP_502_BAD_GATEWAY,
    "invalid_request": 422,
    "assistant_tool_disabled": 422,
    "assistant_tool_plan_invalid": 422,
    "assistant_model_no_tools": 422,
    "assistant_export_unavailable": 503,
    "coach_unavailable": status.HTTP_409_CONFLICT,
    "export_expired": 410,
    "export_too_large": 422,
    "document_edit_conflict": status.HTTP_409_CONFLICT,
    "document_not_ready": status.HTTP_409_CONFLICT,
    "document_pdf_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "messenger_proxy_invalid": 422,
    "messenger_proxy_unreachable": status.HTTP_502_BAD_GATEWAY,
    # A bot token the platform rejects. Not retryable: a revoked token stays revoked, and
    # hammering it makes Telegram disable our webhook.
    "messenger_bot_token_invalid": 422,
    # The chat is gone, the bot was blocked or kicked, or it lost its rights.
    "messenger_chat_unreachable": 409,
    # No link row for this chat. Not an error the user can retry — they must pair first.
    "messenger_not_linked": 403,
    "messenger_file_too_large": status.HTTP_413_CONTENT_TOO_LARGE,
    "messenger_rate_limited": status.HTTP_429_TOO_MANY_REQUESTS,
    "messenger_provider_unreachable": status.HTTP_502_BAD_GATEWAY,
    # A read timeout *after* the request left: the platform may or may not have delivered it.
    # Deliberately absent from RETRYABLE_CODES — Telegram and Bale have no client idempotency key,
    # so a retry can deliver the same report twice.
    "messenger_send_timeout": status.HTTP_504_GATEWAY_TIMEOUT,
    "messenger_send_failed": status.HTTP_502_BAD_GATEWAY,
    "messenger_update_invalid": 422,
    "messenger_webhook_secret_invalid": 401,
    "messenger_pairing_invalid": status.HTTP_400_BAD_REQUEST,
    "messenger_platform_unsupported": 422,
    "conflict": status.HTTP_409_CONFLICT,
    "pbx_source_conflict": status.HTTP_409_CONFLICT,
    "SS-VOICE-0001": status.HTTP_409_CONFLICT,
    "SS-VOICE-0002": status.HTTP_403_FORBIDDEN,
    "SS-VOICE-0003": status.HTTP_503_SERVICE_UNAVAILABLE,
    "SS-VOICE-0004": status.HTTP_503_SERVICE_UNAVAILABLE,
    "SS-VOICE-0005": status.HTTP_503_SERVICE_UNAVAILABLE,
    "SS-VOICE-0006": status.HTTP_409_CONFLICT,
    "subscription_exists": status.HTTP_409_CONFLICT,
    "change_conflict": status.HTTP_409_CONFLICT,
    "plan_not_sellable": 422,
    "plan_code_exists": status.HTTP_409_CONFLICT,
    "plan_in_use": status.HTTP_409_CONFLICT,
    "order_amount_too_large": 422,
    "payment_gateway_unavailable": status.HTTP_502_BAD_GATEWAY,
    "payment_method_unavailable": status.HTTP_409_CONFLICT,
    "worker_timeout": status.HTTP_504_GATEWAY_TIMEOUT,
    "internal": status.HTTP_500_INTERNAL_SERVER_ERROR,
    "tenant_database_maintenance": 503,
    "platform_backup_destination": 422,
    "platform_backup_not_ready": 409,
    "platform_backup_capture_failed": 503,
    "platform_backup_transfer_failed": 503,
    "platform_backup_drill_failed": 503,
    "database_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
}

RETRYABLE_CODES = {
    "insufficient_credit",
    "quota_exceeded",
    "subscription_inactive",
    "rate_limited",
    "internal",
    "payment_gateway_unavailable",
    "meeting_asr_failed",
    "meeting_minutes_failed",
    "meeting_audio_storage_unavailable",
    "document_pdf_unavailable",
    "release_file_unavailable",
    "apk_inspection_unavailable",
    "speaker_storage_unavailable",
    # Only the messenger reasons where the platform definitely did not take the message:
    # a 429 (retry at its own `retry_after`), a connect/DNS/5xx failure, or a plain rejection.
    # `messenger_send_timeout` is absent on purpose — see ERROR_STATUS.
    "messenger_rate_limited",
    "messenger_provider_unreachable",
    "messenger_send_failed",
}


class ApiError(Exception):
    """Error carrying one of the §7.3 codes."""

    def __init__(
        self,
        code: str,
        message: str,
        retryable: bool | None = None,
        retry_after: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        if code not in ERROR_STATUS:
            raise ValueError(f"unknown error code {code}")
        self.code = code
        self.retry_after = retry_after
        self.message = message
        # Machine-readable detail merged into the error body (for example `missing_seqs`).
        self.extra = extra or {}
        self.retryable = code in RETRYABLE_CODES if retryable is None else retryable
        super().__init__(message)

    @property
    def status_code(self) -> int:
        return ERROR_STATUS[self.code]


def error_body(
    code: str,
    message: str,
    retryable: bool,
    request_id: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            **(extra or {}),
            "code": code,
            "message": message,
            "retryable": retryable,
            "request_id": request_id,
        }
    }


def _request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", "-"))


# Pydantic's default messages are English implementation wording ("Input should be greater
# than or equal to 0"), which the admin panel showed verbatim inside a Persian screen. Only
# the field path and the rule matter to the caller; the offending value is never shown.
_VALIDATION_REASONS: tuple[tuple[str, str], ...] = (
    ("field required", "الزامی است"),
    ("missing", "الزامی است"),
    ("greater than or equal to", "باید بزرگ‌تر یا مساوی مقدار مجاز باشد"),
    ("less than or equal to", "باید کوچک‌تر یا مساوی مقدار مجاز باشد"),
    ("greater than", "باید بزرگ‌تر از مقدار مجاز باشد"),
    ("less than", "باید کوچک‌تر از مقدار مجاز باشد"),
    ("at least", "کوتاه‌تر از حد مجاز است"),
    ("at most", "بلندتر از حد مجاز است"),
    ("should match pattern", "قالب درستی ندارد"),
    ("valid integer", "باید عدد صحیح باشد"),
    ("valid string", "باید متن باشد"),
    ("valid uuid", "شناسهٔ معتبر نیست"),
    ("valid datetime", "تاریخ و ساعت معتبر نیست"),
    ("valid boolean", "باید بله یا خیر باشد"),
    ("valid list", "باید فهرست باشد"),
    ("valid dict", "باید شیء باشد"),
    ("valid number", "باید عدد باشد"),
    ("is not a valid", "مقدار معتبر نیست"),
    ("value is not a valid", "مقدار معتبر نیست"),
    ("one of", "از مقدارهای مجاز نیست"),
    ("too short", "کوتاه‌تر از حد مجاز است"),
    ("too long", "بلندتر از حد مجاز است"),
    ("unable to parse", "قابل خواندن نیست"),
)


def _validation_reason(message: str) -> str:
    lowered = message.lower()
    for marker, reason in _VALIDATION_REASONS:
        if marker in lowered:
            return reason
    return "مقدار درستی ندارد"


def _validation_message(exc: RequestValidationError) -> str:
    """Field names and reasons only: submitted values (which can be secrets) are never echoed."""
    parts = []
    for item in exc.errors()[:10]:
        location = ".".join(str(p) for p in item.get("loc", ()) if p not in ("body", "query"))
        parts.append(f"{location or 'request'}: {_validation_reason(str(item.get('msg', '')))}")
    return "؛ ".join(parts) or "درخواست معتبر نیست"


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(
                exc.code, exc.message, exc.retryable, _request_id(request), exc.extra
            ),
            headers={"Retry-After": str(exc.retry_after)} if exc.retry_after else None,
        )

    @app.exception_handler(TenantDatabaseUnavailable)
    async def _tenant_database_unavailable(
        request: Request, exc: TenantDatabaseUnavailable
    ) -> JSONResponse:
        logger.warning(
            "Tenant database unavailable code=%s tenant_id=%s", exc.reason, exc.tenant_id
        )
        return JSONResponse(
            status_code=503,
            content=error_body(
                "tenant_database_maintenance"
                if exc.reason == "maintenance"
                else "database_unavailable",
                "دیتابیس سازمان موقتاً در دسترس نیست. پس از چند لحظه دوباره تلاش کنید.",
                True,
                _request_id(request),
            ),
            headers={"Retry-After": "30"},
        )

    @app.exception_handler(PoolTimeoutError)
    async def _pool_timeout(request: Request, exc: Exception) -> JSONResponse:
        # A starved tenant pool used to block the request until the client gave up.
        logger.warning("Database pool acquire timed out on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=error_body(
                "database_unavailable",
                "سرور موقتاً در دسترس نیست؛ چند لحظه بعد دوباره تلاش کنید",
                True,
                _request_id(request),
            ),
            headers={"Retry-After": "30"},
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_body(
                "invalid_request", _validation_message(exc), False, _request_id(request)
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = {
            400: "invalid_request",
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            405: "invalid_request",
            409: "conflict_idempotency",
            413: "archive_too_large",
            415: "unsupported_audio",
            422: "invalid_request",
            429: "rate_limited",
        }.get(exc.status_code, "internal" if exc.status_code >= 500 else "invalid_request")
        # Only genuine server-side failures (5xx) and rate limits are worth retrying; a malformed
        # request or a missing route will fail the same way every time.
        retryable = exc.status_code >= 500 or exc.status_code == 429
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(code, str(exc.detail), retryable, _request_id(request)),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=error_body("internal", "internal server error", True, _request_id(request)),
        )
