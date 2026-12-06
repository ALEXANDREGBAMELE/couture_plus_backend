from datetime import datetime
import uuid
from sqlalchemy import Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base

class Workshop(Base):
    __tablename__ = "workshops"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    name = Column(String(160), nullable=False)
    owner_name = Column(String(160), nullable=False)
    phone = Column(String(40), nullable=False)
    country = Column(String(80), nullable=False)
    city = Column(String(100), nullable=False)
    currency = Column(String(3), nullable=False, default="XOF")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
