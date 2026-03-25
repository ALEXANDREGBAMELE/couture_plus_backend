from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.crud import client as crud

router = APIRouter(prefix="/clients", tags=["clients"])


@router.post("/")
def create_client(name: str, phone: str, db: Session = Depends(get_db)):

    return crud.create_client(db, name, phone)


@router.get("/")
def get_clients(db: Session = Depends(get_db)):

    return crud.get_clients(db)