from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

class WorkshopCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    owner_name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=6, max_length=40)
    country: str = Field(min_length=2, max_length=80)
    city: str = Field(min_length=2, max_length=100)
    currency: str = Field(default="XOF", min_length=3, max_length=3)

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    workshop: WorkshopCreate

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class GoogleRequest(BaseModel):
    id_token: str = Field(min_length=20)

class WorkshopResponse(WorkshopCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str

class SubscriptionInfo(BaseModel):
    status: Literal["trialing", "trial_expired"]
    trial_started_at: datetime
    trial_ends_at: datetime
    days_remaining: int
    monthly_price: int = 1000
    currency: str = "XOF"

class UserResponse(BaseModel):
    id: str
    email: EmailStr
    role: Literal["user", "superadmin"] = "user"
    workshop: WorkshopResponse | None = None
    subscription: SubscriptionInfo

class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
