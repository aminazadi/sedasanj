import json

from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from app.body_limit import BodyLimitMiddleware


async def _echo(scope, receive, send):
    total = 0
    while True:
        message = await receive()
        total += len(message.get("body", b""))
        if not message.get("more_body"):
            break
    body = str(total).encode()
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": body})


async def _run(chunks: list[bytes], content_type: str, declared: int | None = None) -> list[dict]:
    sent: list[dict] = []
    queue = list(chunks)
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/x",
        "headers": [(b"content-type", content_type.encode())],
        "state": {"request_id": "rid-1"},
    }
    if declared is not None:
        scope["headers"].append((b"content-length", str(declared).encode()))

    async def receive():
        return {"type": "http.request", "body": queue.pop(0), "more_body": bool(queue)}

    async def send(message):
        sent.append(message)

    middleware = BodyLimitMiddleware(_echo, json_limit=100, absolute_limit=1000)
    await middleware(scope, receive, send)
    return sent


def _status(sent: list[dict]) -> int:
    return sent[0]["status"]


def _body(sent: list[dict]) -> bytes:
    return b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")


async def test_declared_json_body_over_the_limit_is_refused() -> None:
    sent = await _run([b"x" * 150], "application/json", declared=150)

    assert _status(sent) == 413
    error = json.loads(_body(sent))["error"]
    assert error["code"] == "request_too_large"
    assert error["request_id"] == "rid-1"


async def test_chunked_json_body_is_counted_without_a_content_length() -> None:
    sent = await _run([b"x" * 60, b"x" * 60], "application/json; charset=utf-8")

    assert _status(sent) == 413
    assert json.loads(_body(sent))["error"]["code"] == "request_too_large"


async def test_multipart_upload_uses_the_absolute_ceiling() -> None:
    sent = await _run([b"x" * 500], "multipart/form-data; boundary=b")

    assert _status(sent) == 200
    assert _body(sent) == b"500"


async def test_multipart_upload_over_the_absolute_ceiling_is_refused() -> None:
    sent = await _run([b"x" * 1500], "multipart/form-data; boundary=b", declared=1500)

    assert _status(sent) == 413


async def test_text_body_is_treated_as_small() -> None:
    sent = await _run([b"x" * 150], "text/plain")

    assert _status(sent) == 413


def test_create_app_installs_the_body_limit_middleware() -> None:
    from app.main import create_app

    app = create_app()

    assert any(entry.cls is BodyLimitMiddleware for entry in app.user_middleware)


def test_json_route_still_accepts_a_normal_body() -> None:
    async def endpoint(request):
        return PlainTextResponse(str(len(await request.body())))

    app = Starlette(routes=[Route("/x", endpoint, methods=["POST"])])
    app.add_middleware(BodyLimitMiddleware, json_limit=1024, absolute_limit=4096)
    response = TestClient(app).post("/x", content=json.dumps({"a": 1}))

    assert response.status_code == 200
    assert response.text == str(len(json.dumps({"a": 1})))
