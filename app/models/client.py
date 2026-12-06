from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey
from app.database import Base
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

class Client(Base):
    __tablename__ = "clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    synced = Column(Boolean, default=False)