from app import metrics


def test_ingest_metrics_do_not_carry_tenant_labels() -> None:
    # Tenant ids in label values explode cardinality and leak customer identifiers into
    # dashboards, so the two ingest counters only expose the outcome.
    assert metrics.ingest_total._labelnames == ("result",)
    assert metrics.credit_rejects_total._labelnames == ()


def test_upload_latency_histogram_records_each_outcome() -> None:
    # One histogram instead of per-route timers keeps the scrape small while still exposing
    # a p95 for the upload path; failures are labelled by their ingest outcome.
    assert metrics.upload_latency_seconds._labelnames == ("result",)
    before = metrics.upload_latency_seconds.labels(result="accepted")._sum.get()
    metrics.upload_latency_seconds.labels(result="accepted").observe(0.25)
    assert metrics.upload_latency_seconds.labels(result="accepted")._sum.get() == before + 0.25
