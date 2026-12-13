from logging.config import fileConfig

from alembic import context

from app.database import Base, engine
from app.models import registry  # noqa: F401  (enregistre tous les modèles dans Base.metadata)

config = context.config
# Appelé depuis l'API, on ne touche pas à la configuration des logs d'uvicorn.
if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_online() -> None:
    def configure(connection):
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # SQLite ne sait pas modifier une colonne : Alembic recrée alors la table.
            render_as_batch=connection.dialect.name == "sqlite",
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()

    connection = config.attributes.get("connection")
    if connection is not None:
        configure(connection)
    else:
        with engine.connect() as connection:
            configure(connection)
            connection.commit()


if context.is_offline_mode():
    raise RuntimeError("Le mode hors ligne d'Alembic n'est pas utilisé : lancez les migrations sur une base.")
run_migrations_online()
