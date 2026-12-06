from sqlalchemy import Column, String, ForeignKey, Enum, DateTime, Boolean, Text
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base
from datetime import datetime
import enum
import uuid

class OrderStatusEnum(str, enum.Enum):
    new = "new"
    in_progress = "in_progress"
    delivered = "delivered"

class Order(Base):
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(Enum(OrderStatusEnum), nullable=False, default=OrderStatusEnum.new)
    order_date = Column(DateTime, default=datetime.utcnow)
    delivery_date = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    reminder_sent = Column(Boolean, default=False)
    last_reminder_date = Column(DateTime, nullable=True)
    synced = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    deleted_at = Column(DateTime, nullable=True)