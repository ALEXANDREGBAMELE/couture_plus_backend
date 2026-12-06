from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api import auth, client, measurement, notification, order, sync
from app.config import CORS_ORIGINS
from app.auth import get_current_user
from app.database import Base, engine
from app.models import finance_transaction, order_item, user, workshop
from app.scheduler.scheduler import scheduler, start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    start_scheduler()
    try:
        yield
    finally:
        scheduler.shutdown()


app = FastAPI(title="Atelier+ API", version="1.1", lifespan=lifespan)

if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )


@app.get("/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}


app.include_router(auth.router)
for router in (client.router, order.router, measurement.router, notification.router, sync.router):
    app.include_router(router, dependencies=[Depends(get_current_user)])
