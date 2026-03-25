from fastapi import FastAPI
from app.database import Base, engine
from app.api import client, measurement, order
from app.scheduler.scheduler import start_scheduler
from app.models.order_item import OrderItem


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Tailor API",
    description="API gestion tailleur",
    version="1.0"
)

@app.on_event("startup")
def start():

    start_scheduler()

app.include_router(client.router)
app.include_router(order.router)
app.include_router(measurement.router)