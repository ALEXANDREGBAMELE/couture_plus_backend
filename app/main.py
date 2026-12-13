from contextlib import asynccontextmanager
import logging
from threading import Event, Thread

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api import admin, auth, client, measurement, notification, order, support, sync
from app.config import CORS_ORIGINS, ENABLE_API_DOCS
from app.auth import get_current_user
from app.database import Base, engine
from app.models import finance_transaction, order_item, support_ticket, user, workshop
from app.scheduler.scheduler import scheduler, start_scheduler

logger = logging.getLogger("uvicorn.error")
database_ready = Event()


def initialize_database():
    try:
        with engine.begin() as connection:
            Base.metadata.create_all(bind=connection)
            user_columns = {column["name"] for column in inspect(connection).get_columns("users")}
            if "role" not in user_columns:
                connection.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(32) NOT NULL DEFAULT 'user'"))
            # Numéro de l'atelier devenu facultatif (voir migrations/004_optional_workshop_phone.sql).
            workshop_phone = next((column for column in inspect(connection).get_columns("workshops") if column["name"] == "phone"), None)
            if workshop_phone and not workshop_phone["nullable"] and connection.dialect.name == "postgresql":
                connection.execute(text("ALTER TABLE workshops ALTER COLUMN phone DROP NOT NULL"))
        database_ready.set()
        logger.info("Database initialization completed")
    except Exception:
        logger.exception("Database initialization failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Do not block Uvicorn from binding Render's assigned port while PostgreSQL
    # is waking up. Render probes /ready and only routes traffic after DB setup.
    database_ready.clear()
    logger.info("Starting database initialization in background")
    Thread(target=initialize_database, name="database-initialization", daemon=True).start()
    start_scheduler()
    try:
        yield
    finally:
        scheduler.shutdown()


docs_options = {} if ENABLE_API_DOCS else {"docs_url": None, "redoc_url": None, "openapi_url": None}
app = FastAPI(title="Atelier+ API", version="1.1", lifespan=lifespan, **docs_options)

if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )


@app.get("/health")
def health():
    if not database_ready.is_set():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database initialization is not ready")
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/ready")
def ready():
    if not database_ready.is_set():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database initialization is not ready")
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ready"}


@app.get("/live")
def live():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(support.router)
app.include_router(admin.router)
for router in (client.router, order.router, measurement.router, notification.router, sync.router):
    app.include_router(router, dependencies=[Depends(get_current_user)])
