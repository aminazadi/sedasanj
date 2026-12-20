import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4
from zipfile import ZipFile

import pytest

from app.errors import ApiError
from app.models import ExportJob
from app.services.export_center import jobs, params
from app.services.export_center.bundle import BundleWriter, safe_name
from app.services.storage import MemoryStorage

TENANT = uuid4()


def test_params_validate_the_json_filter_payload() -> None:
    assert params.mapping(None) == {}
    assert params.mapping({"q": "x"}) == {"q": "x"}
    with pytest.raises(ApiError):
        params.mapping(["not", "a", "mapping"])
    assert params.text({"q": "  hi  "}, "q") == "hi"
    assert params.text({"q": ""}, "q") is None
    assert params.text({}, "q") is None
    with pytest.raises(ApiError):
        params.text({"q": 5}, "q")
    with pytest.raises(ApiError):
        params.text({"q": "x" * 300}, "q")
    assert params.date({"from": "1405/01/01"}, "from") == "1405/01/01"
    assert params.date({}, "from") is None
    assert params.flag({}, "audio") is False
    assert params.flag({"audio": True}, "audio") is True
    with pytest.raises(ApiError):
        params.flag({"audio": "yes"}, "audio")
    assert params.choice({}, "format", ("pdf", "md")) == "pdf"
    assert params.choice({"format": "md"}, "format", ("pdf", "md")) == "md"
    with pytest.raises(ApiError):
        params.choice({"format": "zip"}, "format", ("pdf", "md"))
    assert params.choices({}, "formats", ("md", "pdf")) == ("md", "pdf")
    assert params.choices({"formats": ["pdf"]}, "formats", ("md", "pdf")) == ("pdf",)
    with pytest.raises(ApiError):
        params.choices({"formats": ["docx"]}, "formats", ("md", "pdf"))


def test_safe_name_strips_traversal_and_bounds_length() -> None:
    assert safe_name("../../etc/passwd") == "etc/passwd"
    assert safe_name("/a/./b//c") == "a/b/c"
    assert safe_name("") == "file"
    long = safe_name("x" * 400)
    assert len(long) == 200


async def test_bundle_streams_storage_and_writes_a_manifest(tmp_path) -> None:
    storage = MemoryStorage()
    await storage.put("tenant/call.wav", b"RIFF" * 100)
    path = tmp_path / "bundle.zip"
    with BundleWriter(path, byte_limit=1_000_000) as bundle:
        bundle.add_text("calls.csv", "id\n1\n")
        await bundle.add_storage("audio/1.wav", storage, "tenant/call.wav")
        bundle.add_manifest({"count": 1})
    with ZipFile(path) as archive:
        assert archive.namelist() == ["calls.csv", "audio/1.wav", "manifest.json"]
        assert archive.read("audio/1.wav") == b"RIFF" * 100
        assert json.loads(archive.read("manifest.json")) == {"count": 1}


async def test_bundle_refuses_to_cross_the_byte_limit(tmp_path) -> None:
    storage = MemoryStorage()
    await storage.put("big", b"x" * 2048)
    with (
        pytest.raises(ApiError) as error,
        BundleWriter(tmp_path / "bundle.zip", byte_limit=1024) as bundle,
    ):
        await bundle.add_storage("big.bin", storage, "big")
    assert error.value.code == "export_too_large"


def _job(**overrides: object) -> ExportJob:
    values: dict[str, object] = {
        "id": uuid4(),
        "tenant_id": TENANT,
        "kind": "calls",
        "format": "zip",
        "status": "succeeded",
        "progress_done": 10,
        "progress_total": 10,
        "item_count": 10,
        "object_key": "exports/t/j/bundle.zip",
        "expires_at": datetime.now(UTC) + timedelta(days=1),
    }
    values.update(overrides)
    return ExportJob(**values)


def test_view_exposes_download_only_for_a_live_artifact() -> None:
    live = jobs.view(_job())
    assert live["can_download"] is True
    assert live["can_cancel"] is False
    assert live["can_retry"] is False
    expired = jobs.view(_job(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    assert expired["can_download"] is False
    running = jobs.view(_job(status="running"))
    assert running["can_cancel"] is True
    failed = jobs.view(_job(status="failed", object_key=None))
    assert failed["can_retry"] is True
    assert failed["can_download"] is False
