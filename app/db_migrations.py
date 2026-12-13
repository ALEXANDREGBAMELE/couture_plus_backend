"""Migrations du schéma (Alembic), appliquées au démarrage de l'API.

Les bases créées avant Alembic (create_all au démarrage + scripts SQL manuels du
dossier migrations/) sont d'abord mises au niveau du schéma de départ, puis
marquées à la révision 0001_baseline, avant d'appliquer les révisions suivantes.
"""
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection, Engine

from app.database import Base, engine as default_engine
from app.models import registry  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
BASELINE_REVISION = "0001_baseline"
LEGACY_SQL_DIR = ROOT / "migrations"


def alembic_config(connection: Connection | None = None) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    config.attributes["configure_logger"] = False
    if connection is not None:
        config.attributes["connection"] = connection
    return config


def head_revision() -> str:
    return ScriptDirectory.from_config(alembic_config()).get_current_head()


def current_revision(connection: Connection) -> str | None:
    return MigrationContext.configure(connection).get_current_revision()


def _bridge_legacy_schema(connection: Connection) -> None:
    """Met une base d'avant Alembic au niveau de 0001_baseline (opérations idempotentes)."""
    # Tables ajoutées au modèle mais jamais créées (create_all ne crée que les tables absentes).
    Base.metadata.create_all(bind=connection)
    if connection.dialect.name == "postgresql":
        # Scripts historiques, tous écrits en IF NOT EXISTS / DROP NOT NULL : sans effet s'ils sont déjà passés.
        for script in sorted(LEGACY_SQL_DIR.glob("*.sql")):
            sql = script.read_text(encoding="utf-8").replace("BEGIN;", "").replace("COMMIT;", "")
            for statement in (part.strip() for part in sql.split(";")):
                if statement:
                    connection.execute(text(statement))
    else:
        columns = {column["name"] for column in inspect(connection).get_columns("users")}
        if "role" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(32) NOT NULL DEFAULT 'user'"))


def run_migrations(engine: Engine = default_engine) -> None:
    with engine.begin() as connection:
        tables = set(inspect(connection).get_table_names())
        config = alembic_config(connection)
        if "alembic_version" not in tables and "users" in tables:
            _bridge_legacy_schema(connection)
            command.stamp(config, BASELINE_REVISION)
        command.upgrade(config, "head")
