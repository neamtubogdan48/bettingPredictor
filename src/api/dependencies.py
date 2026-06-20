from sqlalchemy.orm import sessionmaker
from src.database.models import engine


def get_db():
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
