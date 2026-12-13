"""Importe tous les modèles pour qu'ils soient enregistrés dans Base.metadata (Alembic, tests)."""
from app.models import (  # noqa: F401
    client,
    finance_transaction,
    measurement,
    notification,
    order,
    order_item,
    support_ticket,
    user,
    workshop,
)
