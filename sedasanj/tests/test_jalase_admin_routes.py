from app.main import app


def test_jalase_customer_admin_routes_are_mounted() -> None:
    """The page is useless if the router is not included in the app.

    This regressed once: the router existed and its functions passed direct
    tests, but ``main.py`` never included it, so production answered 404.
    """
    paths = app.other_asgi_app.openapi()["paths"]
    assert "/v1/admin/jalase/customers" in paths
    assert "/v1/admin/jalase/customers/{tenant_id}" in paths
