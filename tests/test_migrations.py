import os

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from app.database import Base, engine
from app.db_migrations import current_revision, head_revision, run_migrations
from tests.conftest import TEMP_DIR

ON_SQLITE = engine.dialect.name == "sqlite"


def test_database_is_at_head(client):
    with engine.connect() as connection:
        assert current_revision(connection) == head_revision()


def test_models_match_migrations(client):
    """Échoue si un modèle a changé sans migration : lancer `alembic revision --autogenerate -m "..."`."""
    # SQLite ne relit pas fidèlement les types (UUID, Enum) : on n'y compare que la structure.
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection, opts={"compare_type": not ON_SQLITE}), Base.metadata)
    assert diff == []


def test_migrations_are_idempotent(client):
    run_migrations()
    with engine.connect() as connection:
        assert current_revision(connection) == head_revision()


@pytest.mark.skipif(not ON_SQLITE, reason="scénario d'une base historique simulé sur SQLite")
def test_legacy_database_is_bridged_and_stamped():
    """Base créée avant Alembic : tables présentes, sans alembic_version ni colonne role."""
    path = TEMP_DIR / "legacy.db"
    if path.exists():
        os.remove(path)
    legacy = create_engine(f"sqlite:///{path}")
    with legacy.begin() as connection:
        connection.execute(text(
            "CREATE TABLE users (id CHAR(32) PRIMARY KEY, email VARCHAR(320) NOT NULL UNIQUE, "
            "password_hash VARCHAR(255), google_sub VARCHAR(255), created_at DATETIME NOT NULL)"
        ))
        connection.execute(text(
            "INSERT INTO users (id, email, created_at) VALUES ('0123456789abcdef0123456789abcdef', 'old@example.com', '2025-01-01')"
        ))

    run_migrations(legacy)

    with legacy.connect() as connection:
        inspector = inspect(connection)
        assert current_revision(connection) == head_revision()
        assert "role" in {c["name"] for c in inspector.get_columns("users")}
        assert {"orders", "order_items", "measurements", "workshops", "support_tickets"} <= set(inspector.get_table_names())
        assert "ix_order_items_order_id" in {i["name"] for i in inspector.get_indexes("order_items")}
        assert connection.execute(text("SELECT role FROM users")).scalar_one() == "user"
    legacy.dispose()
