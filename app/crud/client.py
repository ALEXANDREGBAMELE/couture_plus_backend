from sqlalchemy.orm import Session
from app.models.client import Client

def create_client(db: Session, name: str, phone: str, user_id):

    client = Client(
        name=name,
        phone=phone,
        user_id=user_id
    )

    db.add(client)
    db.commit()
    db.refresh(client)

    return client


def get_clients(db: Session, user_id):

    return db.query(Client).filter(Client.user_id == user_id).all()
