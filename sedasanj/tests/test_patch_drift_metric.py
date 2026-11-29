from app.metrics import patch_drift_total
from app.routers.module_updates import _observe_patch_drift


def _value(check: str, status: str) -> float:
    return patch_drift_total.labels(check=check, status=status)._value.get()


def test_patch_drift_counts_only_hook_checks_that_are_not_ok() -> None:
    before_warn = _value("core_patch", "warn")
    before_fail = _value("mixmon_globals", "fail")
    before_ok = _value("core_patch", "ok")

    _observe_patch_drift(
        [
            {"id": "core_patch", "status": "warn"},
            {"id": "mixmon_globals", "status": "fail"},
            {"id": "core_patch", "status": "ok"},
            {"id": "disk_space", "status": "fail"},
        ]
    )

    assert _value("core_patch", "warn") == before_warn + 1
    assert _value("mixmon_globals", "fail") == before_fail + 1
    assert _value("core_patch", "ok") == before_ok


def test_patch_drift_metric_labels_and_help() -> None:
    assert patch_drift_total._labelnames == ("check", "status")
    assert "recording hook" in patch_drift_total._documentation
