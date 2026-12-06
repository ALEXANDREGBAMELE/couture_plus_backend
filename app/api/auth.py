from fastapi import APIRouter, Depends, HTTPException, status
from google.auth.exceptions import TransportError
from google.auth.transport import requests
from google.oauth2 import id_token
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_current_user, password_hash
from app.config import GOOGLE_CLIENT_IDS, SUPERADMIN_EMAILS
from app.database import get_db
from app.models.user import User
from app.models.workshop import Workshop
from app.schemas.auth import AuthResponse, GoogleRequest, LoginRequest, RegisterRequest, UserResponse, WorkshopCreate, WorkshopResponse
from app.subscriptions import subscription_for

router = APIRouter(prefix="/auth", tags=["authentication"])


def response_for(user: User, db: Session) -> AuthResponse:
    if user.email.lower() in SUPERADMIN_EMAILS and user.role != "superadmin":
        user.role = "superadmin"
        db.commit()
        db.refresh(user)
    workshop = db.query(Workshop).filter(Workshop.owner_user_id == user.id).first()
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserResponse(
            id=str(user.id), email=user.email, role=user.role,
            workshop=WorkshopResponse.model_validate({**workshop.__dict__, "id": str(workshop.id)}) if workshop else None,
            subscription=subscription_for(user.created_at),
        ),
    )


def create_workshop(db: Session, user: User, values):
    workshop = Workshop(owner_user_id=user.id, **values.model_dump())
    db.add(workshop)
    db.commit()
    db.refresh(workshop)
    return workshop


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    email = str(request.email).strip().lower()
    if db.query(User.id).filter(User.email == email).first():
        raise HTTPException(409, "Cette adresse e-mail possède déjà un compte.")
    user = User(email=email, password_hash=password_hash.hash(request.password))
    db.add(user)
    try:
        db.flush()
        create_workshop(db, user, request.workshop)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Cette adresse e-mail possède déjà un compte.")
    return response_for(user, db)


@router.post("/login", response_model=AuthResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == str(request.email).strip().lower()).first()
    if user is None or not user.password_hash or not password_hash.verify(request.password, user.password_hash):
        raise HTTPException(401, "Adresse e-mail ou mot de passe incorrect.")
    return response_for(user, db)


@router.post("/google", response_model=AuthResponse)
def google_login(request: GoogleRequest, db: Session = Depends(get_db)):
    if not GOOGLE_CLIENT_IDS:
        raise HTTPException(503, "La connexion Google n'est pas configurée.")
    try:
        claims = id_token.verify_oauth2_token(request.id_token, requests.Request(), audience=GOOGLE_CLIENT_IDS)
    except TransportError:
        raise HTTPException(503, "La vérification Google est temporairement indisponible. Réessayez.")
    except ValueError:
        raise HTTPException(401, "Jeton Google invalide ou expiré.")
    # verify_oauth2_token validates signature, expiration, issuer and audience.
    # Keep explicit identity checks before linking/creating a local account.
    if claims.get("iss") not in {"accounts.google.com", "https://accounts.google.com"}:
        raise HTTPException(401, "Émetteur du jeton Google invalide.")
    google_sub = claims.get("sub")
    email = str(claims.get("email", "")).strip().lower()
    if not isinstance(google_sub, str) or not google_sub:
        raise HTTPException(401, "Identifiant Google absent du jeton.")
    if not email or claims.get("email_verified") is not True:
        raise HTTPException(401, "Google n'a pas confirmé cette adresse e-mail.")
    user = db.query(User).filter(User.google_sub == google_sub).first()
    if user is None:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.google_sub = google_sub
        else:
            user = User(email=email, google_sub=google_sub)
            db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            user = db.query(User).filter(User.google_sub == google_sub).first()
            if user is None:
                raise HTTPException(409, "Un compte existe déjà pour cette adresse e-mail.")
        db.refresh(user)
    return response_for(user, db)


@router.get("/me", response_model=UserResponse)
def current_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    workshop = db.query(Workshop).filter(Workshop.owner_user_id == user.id).first()
    return UserResponse(
        id=str(user.id),
        email=user.email,
        role=user.role,
        workshop=WorkshopResponse.model_validate({**workshop.__dict__, "id": str(workshop.id)}) if workshop else None,
        subscription=subscription_for(user.created_at),
    )


@router.put("/workshop", response_model=WorkshopResponse)
def update_workshop(values: WorkshopCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    workshop = db.query(Workshop).filter(Workshop.owner_user_id == user.id).first()
    if not workshop:
        workshop = Workshop(owner_user_id=user.id, **values.model_dump())
        db.add(workshop)
    else:
        for key, value in values.model_dump().items():
            setattr(workshop, key, value)
    db.commit()
    db.refresh(workshop)
    return WorkshopResponse.model_validate({**workshop.__dict__, "id": str(workshop.id)})
