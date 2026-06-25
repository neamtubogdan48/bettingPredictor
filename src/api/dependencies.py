from src.database.session import get_session_factory


SessionLocal = get_session_factory()

# Dependency function to get a database session
def get_db():
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
