"""Index sur les clés étrangères parcourues par la sync, la restauration et les rappels.

Revision ID: 0002_foreign_key_indexes
Revises: 0001_baseline
Create Date: 2026-12-13
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_foreign_key_indexes"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None

INDEXES = (
    ("ix_order_items_order_id", "order_items", "order_id"),
    ("ix_measurements_order_item_id", "measurements", "order_item_id"),
    ("ix_notifications_order_id", "notifications", "order_id"),
)


def _existing(table):
    return {index["name"] for index in sa.inspect(op.get_bind()).get_indexes(table)}


def upgrade() -> None:
    for name, table, column in INDEXES:
        # Une table créée par l'ancien démarrage (create_all) peut déjà avoir l'index.
        if name not in _existing(table):
            op.create_index(name, table, [column])


def downgrade() -> None:
    for name, table, _ in INDEXES:
        if name in _existing(table):
            op.drop_index(name, table_name=table)
