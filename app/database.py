from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import DATABASE_URL

engine_options = {"pool_pre_ping": True}
if DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg2://")):
    # Fail promptly when the hosted database is unreachable instead of holding
    # Render's startup probe open indefinitely.
    engine_options["connect_args"] = {"connect_timeout": 10}

engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependency pour FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
