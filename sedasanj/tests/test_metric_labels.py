from app import metrics


def test_ingest_metrics_do_not_carry_tenant_labels() -> None:
    # Tenant ids in label values explode cardinality and leak customer identifiers into
    # dashboards, so the two ingest counters only expose the outcome.
    assert metrics.ingest_total._labelnames == ("result",)
    assert metrics.credit_rejects_total._labelnames == ()
