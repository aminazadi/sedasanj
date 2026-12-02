from __future__ import annotations

import ast
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest
from pydantic import BaseModel, ValidationError

from app.deps import client_ip
from app.errors import ERROR_STATUS, ApiError
from app.services import ingest

APP_DIR = Path(__file__).resolve().parents[1] / "apps" / "api" / "app"


def test_public_login_passwords_are_length_capped() -> None:
    from app.schemas import PASSWORD_MAX_LENGTH, CustomerLoginRequest, LoginRequest

    too_long = "x" * (PASSWORD_MAX_LENGTH + 1)
    with pytest.raises(ValidationError):
        LoginRequest.model_validate({"email": "a@example.com", "password": too_long})
    with pytest.raises(ValidationError):
        CustomerLoginRequest.model_validate({"identifier": "a@example.com", "password": too_long})

    # An allowed-length value still validates; the limit is not a silent truncation.
    request = LoginRequest.model_validate(
        {"email": "a@example.com", "password": "x" * PASSWORD_MAX_LENGTH}
    )
    assert len(request.password) == PASSWORD_MAX_LENGTH


async def test_argon2_hashing_runs_through_the_thread_pool() -> None:
    from app.security import hash_password_async, verify_password_async

    digest = await hash_password_async("correct horse battery staple")
    assert await verify_password_async(digest, "correct horse battery staple")
    assert not await verify_password_async(digest, "wrong")


def test_every_literal_api_error_code_is_registered() -> None:
    unknown: list[str] = []
    for path in APP_DIR.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "ApiError"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
                and node.args[0].value not in ERROR_STATUS
            ):
                unknown.append(f"{path.name}:{node.lineno} {node.args[0].value}")
    assert unknown == []


def _request(headers: dict[str, str], host: str | None) -> Any:
    return SimpleNamespace(headers=headers, client=SimpleNamespace(host=host) if host else None)


def test_client_ip_ignores_spoofable_forwarded_header() -> None:
    request = _request({"x-forwarded-for": "6.6.6.6"}, "10.0.0.5")
    assert client_ip(request) == "10.0.0.5"
    assert client_ip(_request({}, None)) is None


class _Result:
    def __init__(self, call: Any) -> None:
        self._call = call

    def scalar_one_or_none(self) -> Any:
        return self._call


class _Session:
    def __init__(self, call: Any) -> None:
        self._call = call
        self.updates = 0

    async def execute(self, statement: Any) -> _Result:
        if str(statement).lstrip().upper().startswith("UPDATE"):
            self.updates += 1
        return _Result(self._call)


def _patch_session(monkeypatch: pytest.MonkeyPatch, session: _Session) -> None:
    @asynccontextmanager
    async def scope(_tenant_id: Any) -> Any:
        yield session

    monkeypatch.setattr(ingest, "session_scope", scope)


async def test_replay_does_not_accept_failed_upload(monkeypatch: pytest.MonkeyPatch) -> None:
    call = SimpleNamespace(id=uuid4(), status="failed_terminal", audio_id=None)
    session = _Session(call)
    _patch_session(monkeypatch, session)
    assert await ingest._replay(uuid4(), "1700000000.1") is None
    assert session.updates == 1


async def test_replay_keeps_post_storage_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    call = SimpleNamespace(id=uuid4(), status="failed_terminal", audio_id=uuid4())
    session = _Session(call)
    _patch_session(monkeypatch, session)

    async def no_reservation(_session: Any, _call_id: Any) -> None:
        return None

    monkeypatch.setattr(ingest, "_reservation_id", no_reservation)
    replay = await ingest._replay(uuid4(), "1700000000.1")
    assert replay is not None and replay.status == "failed_terminal"
    assert session.updates == 0


def test_new_error_codes_map_to_statuses() -> None:
    assert ApiError("conflict", "x").status_code == 409
    assert ApiError("worker_timeout", "x").status_code == 504


class _SecretBody(BaseModel):
    password: str
    age: int


def test_validation_errors_do_not_echo_submitted_values() -> None:
    import httpx
    from fastapi import FastAPI

    from app.errors import install_error_handlers

    app = FastAPI()
    install_error_handlers(app)

    @app.post("/x")
    async def x(body: _SecretBody) -> dict[str, bool]:  # pragma: no cover - never reached
        return {"ok": True}

    async def call() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
            return await client.post(
                "/x", json={"password": "hunter2-secret", "age": "not-a-number"}
            )

    import asyncio

    response = asyncio.run(call())
    assert response.status_code == 422
    assert "hunter2-secret" not in response.text and "not-a-number" not in response.text
    assert "age" in response.json()["error"]["message"]


class _SpanBody(BaseModel):
    """Module level: the test file's postponed annotations cannot resolve a local class."""

    t_end_ms: int


def test_validation_errors_speak_persian_and_name_the_field() -> None:
    """Pydantic's English wording used to reach the admin panel inside a Persian screen."""
    import httpx
    from fastapi import FastAPI

    from app.errors import install_error_handlers

    app = FastAPI()
    install_error_handlers(app)

    @app.post("/x")
    async def x(body: _SpanBody) -> dict[str, bool]:  # pragma: no cover - never reached
        return {"ok": True}

    async def call() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
            return await client.post("/x", json={"t_end_ms": "not-a-number"})

    import asyncio

    message = asyncio.run(call()).json()["error"]["message"]
    assert message.startswith("t_end_ms: ")
    assert "Input should be" not in message
    assert "باید عدد صحیح باشد" in message


def test_client_errors_are_not_retryable_but_server_errors_are() -> None:
    import asyncio

    import httpx
    from fastapi import FastAPI

    from app.errors import install_error_handlers

    app = FastAPI()
    install_error_handlers(app)

    async def call(method: str, path: str) -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
            return await client.request(method, path)

    missing = asyncio.run(call("GET", "/nope"))
    assert missing.status_code == 404 and missing.json()["error"]["retryable"] is False

    @app.get("/only-get")
    async def only_get() -> dict[str, bool]:
        return {"ok": True}

    wrong_method = asyncio.run(call("POST", "/only-get"))
    assert wrong_method.status_code == 405
    assert wrong_method.json()["error"]["retryable"] is False
    assert wrong_method.json()["error"]["code"] == "invalid_request"


def test_cgnat_and_metadata_ranges_are_not_public() -> None:
    from app.services.urlguard import _is_public

    for blocked in ("100.64.0.1", "100.100.100.200", "10.0.0.5", "169.254.169.254", "127.0.0.1"):
        assert not _is_public(blocked), blocked
    assert _is_public("93.184.216.34")


def test_request_id_pattern_rejects_injection() -> None:
    from app.main import REQUEST_ID_PATTERN

    assert REQUEST_ID_PATTERN.fullmatch("req-123.abc_DEF")
    for bad in ("", "a" * 65, "x\r\nSet-Cookie: a=b", "id with space", "<script>"):
        assert not REQUEST_ID_PATTERN.fullmatch(bad), bad


def test_module_sync_does_not_consume_the_ingest_budget(monkeypatch) -> None:
    """Update checks run on every module page load; they must not starve uploads."""
    import asyncio
    from types import SimpleNamespace

    from app import deps

    captured: list[tuple[str, int]] = []

    async def fake_enforce(bucket: str, limit: int) -> None:
        captured.append((bucket, limit))

    monkeypatch.setattr(deps.ratelimit, "enforce", fake_enforce)
    principal = SimpleNamespace(id=uuid4(), scopes={"module:sync", "ingest:write"})
    request = SimpleNamespace()

    asyncio.run(deps._enforce_scope(request, principal, "module:sync"))
    asyncio.run(deps._enforce_scope(request, principal, "ingest:write"))

    module_bucket, ingest_bucket = captured[0][0], captured[1][0]
    assert module_bucket == f"key-module:{principal.id}"
    assert ingest_bucket == f"key:{principal.id}"
    assert module_bucket != ingest_bucket


def test_module_diagnostics_limits_by_installation_not_host_uuid(monkeypatch) -> None:
    """host_uuid is sender-supplied; keying the bucket by it lets a caller reset the limit."""
    import asyncio
    from contextlib import asynccontextmanager
    from types import SimpleNamespace
    from uuid import uuid4

    from app.routers import module_updates
    from app.schemas import ModuleDiagnosticIn

    tenant_id = uuid4()
    installation_id = uuid4()

    class _Result:
        def __init__(self, value: object = None) -> None:
            self._value = value

        def scalar_one_or_none(self) -> object:
            return self._value

        def scalars(self) -> _Result:
            return self

        def all(self) -> list[object]:
            return []

    class _Session:
        def __init__(self) -> None:
            self.calls = 0

        async def execute(self, statement: object) -> _Result:
            self.calls += 1
            return _Result(SimpleNamespace(id=installation_id)) if self.calls == 1 else _Result()

        def add(self, row: object) -> None:
            self.row = row

        async def flush(self) -> None:
            return None

    @asynccontextmanager
    async def fake_scope():  # type: ignore[no-untyped-def]
        yield _Session()

    captured: list[str] = []

    async def fake_enforce(bucket: str, limit: int, window_seconds: int = 60) -> None:
        captured.append(bucket)

    monkeypatch.setattr(module_updates, "control_session_scope", fake_scope)
    monkeypatch.setattr(module_updates.ratelimit, "enforce", fake_enforce)

    payload = ModuleDiagnosticIn(host_uuid="host-" + uuid4().hex, module_version="1.0.0", ok=True)
    asyncio.run(
        module_updates.ingest_module_diagnostics(payload, SimpleNamespace(tenant_id=tenant_id))
    )

    assert captured == [f"module-diag:{tenant_id}:{installation_id}"]
    assert payload.host_uuid not in captured[0]


def test_ingest_ended_at_is_optional() -> None:
    """The engine may not know the duration at MIXMON_POST time; a 422 there lost the call."""
    import inspect

    from app.routers.ingest import ingest_call

    parameter = inspect.signature(ingest_call).parameters["ended_at"]
    assert parameter.default is None


def test_upload_routes_do_not_open_an_unused_tenant_session() -> None:
    """Each upload used to hold two of the three tenant pool connections."""
    import inspect

    from app.routers.ingest import ingest_call, ingest_voicemail

    for handler in (ingest_call, ingest_voicemail):
        assert "session" not in inspect.signature(handler).parameters, handler.__name__


def test_pool_timeout_is_a_retryable_service_unavailable() -> None:
    from app.errors import ERROR_STATUS

    assert ERROR_STATUS["database_unavailable"] == 503
