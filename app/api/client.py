from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.crud import client as crud
from app.auth import get_current_user
from app.models.user import User

router = APIRouter(prefix="/clients", tags=["clients"])


@router.post("/")
def create_client(name: str, phone: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):

    return crud.create_client(db, name, phone, user.id)


@router.get("/")
def get_clients(user: User = Depends(get_current_user), db: Session = Depends(get_db)):

    return crud.get_clients(db, user.id)
