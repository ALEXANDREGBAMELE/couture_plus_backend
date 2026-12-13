import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ISSUER = os.getenv("JWT_ISSUER", "atelier-plus-api")
JWT_ACCESS_TOKEN_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "10080"))
GOOGLE_CLIENT_IDS = [value.strip() for value in os.getenv("GOOGLE_CLIENT_IDS", "").split(",") if value.strip()]
SUPERADMIN_EMAILS = {value.strip().lower() for value in os.getenv("SUPERADMIN_EMAILS", "").split(",") if value.strip()}
# Documentation interactive (/docs, /redoc, /openapi.json) : désactivée sauf si ENABLE_API_DOCS=true.
ENABLE_API_DOCS = os.getenv("ENABLE_API_DOCS", "false").strip().lower() in {"1", "true", "yes"}
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL must be configured")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 characters")
