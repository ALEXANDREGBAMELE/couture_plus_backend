from fastapi import APIRouter, Depends, HTTPException, Request, status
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
from app.rate_limit import (client_ip, ensure_allowed, login_failures_by_email, login_failures_by_ip,
                            registrations_by_ip)
from app.schemas.auth import AuthResponse, GoogleRequest, LoginRequest, RegisterRequest, UserResponse, WorkshopCreate, WorkshopResponse
from app.subscriptions import subscription_for

router = APIRouter(prefix="/auth", tags=["authentication"])
DUMMY_PASSWORD_HASH = password_hash.hash("atelier-plus-dummy-password")


def response_for(user: User, db: Session, email_verified: bool = False) -> AuthResponse:
    # L'inscription par mot de passe ne prouve pas la possession de l'adresse :
    # seule une adresse confirmée par Google peut être promue superadmin.
    if email_verified and user.email.lower() in SUPERADMIN_EMAILS and user.role != "superadmin":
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
def register(request: RegisterRequest, http_request: Request, db: Session = Depends(get_db)):
    ip = client_ip(http_request)
    ensure_allowed(registrations_by_ip, ip)
    registrations_by_ip.hit(ip)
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
def login(request: LoginRequest, http_request: Request, db: Session = Depends(get_db)):
    email = str(request.email).strip().lower()
    ip = client_ip(http_request)
    ensure_allowed(login_failures_by_email, email)
    ensure_allowed(login_failures_by_ip, ip)
    user = db.query(User).filter(User.email == email).first()
    if user is None or not user.password_hash:
        # Calcule quand même un hash pour ne pas révéler par le temps de réponse
        # qu'aucun compte à mot de passe n'existe pour cette adresse.
        password_hash.verify(request.password, DUMMY_PASSWORD_HASH)
        valid = False
    else:
        valid = password_hash.verify(request.password, user.password_hash)
    if not valid:
        login_failures_by_email.hit(email)
        login_failures_by_ip.hit(ip)
        raise HTTPException(401, "Adresse e-mail ou mot de passe incorrect.")
    login_failures_by_email.reset(email)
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
        if user and user.password_hash:
            # Ce compte a été créé par mot de passe sans vérification de l'adresse :
            # le relier à Google laisserait son créateur (peut-être un tiers ayant
            # réservé l'adresse) garder l'accès au compte du vrai propriétaire.
            raise HTTPException(409, "Un compte avec mot de passe existe déjà pour cette adresse. Connectez-vous avec votre mot de passe.")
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
    return response_for(user, db, email_verified=True)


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
