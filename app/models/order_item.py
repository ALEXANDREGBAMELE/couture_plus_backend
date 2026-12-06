from sqlalchemy import Column, String, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base
import uuid
from datetime import datetime

class OrderItem(Base):

    __tablename__ = "order_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    cloth_type = Column(String)

    model_image = Column(String)

    fabric_image = Column(String)

    status = Column(String(20), nullable=False, default="new")

    delivery_date = Column(DateTime, nullable=True)

    order_id = Column(UUID(as_uuid=True),
                      ForeignKey("orders.id", ondelete="CASCADE"))