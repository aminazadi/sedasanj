import runpy
from pathlib import Path

import sqlalchemy as sa

from alembic import context, op


def test_panel_install_help_round_trip(monkeypatch):
    migration = runpy.run_path(
        str(Path(__file__).parents[1] / "apps/api/alembic/versions/0233_panel_install_help.py")
    )
    with sa.create_engine("sqlite://").begin() as connection:
        connection.connection.create_function("now", 0, lambda: "2026-12-26")
        connection.exec_driver_sql(
            "CREATE TABLE help_articles (id INTEGER PRIMARY KEY, slug TEXT UNIQUE, title, "
            "summary, body_html, body_plain, kind, status, position, published_at)"
        )
        connection.exec_driver_sql(
            "CREATE TABLE help_error_codes (code TEXT UNIQUE, article_id, source, severity, "
            "title, quick_action)"
        )
        monkeypatch.setattr(op, "get_bind", lambda: connection)
        target = {"target": "tenant"}
        monkeypatch.setattr(context, "get_x_argument", lambda **kwargs: target)
        migration["upgrade"]()
        assert not connection.exec_driver_sql("SELECT * FROM help_articles").all()
        target.clear()
        migration["upgrade"]()
        migration["upgrade"]()
        body = connection.exec_driver_sql(
            "SELECT body_html FROM help_error_codes JOIN help_articles ON article_id = id "
            "WHERE code = 'panel_install_failed' AND status = 'published'"
        ).scalar_one()
        assert "Add to Home Screen" in body
        migration["downgrade"]()
        assert not connection.exec_driver_sql("SELECT * FROM help_error_codes").all()
        assert not connection.exec_driver_sql("SELECT * FROM help_articles").all()
