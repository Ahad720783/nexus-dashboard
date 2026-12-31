from typing import Union
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import DATABASE_URL, build_database_url


# def create_db_engine(url: Union[str, URL, None] = None):
#     target_url = build_database_url() if url is None else url
#     parsed = make_url(target_url) if isinstance(target_url, str) else target_url
#     connect_args = {"check_same_thread": False} if parsed.drivername.startswith("sqlite") else {}
#     return create_engine(parsed, pool_pre_ping=True, connect_args=connect_args)

def create_db_engine(url: Union[str, URL, None] = None):
    import os

    target_url = build_database_url() if url is None else url
    parsed = make_url(target_url) if isinstance(target_url, str) else target_url

    connect_args = {}

    if parsed.drivername.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    elif parsed.drivername.startswith("mysql+pymysql"):
        ca_path = os.getenv("DB_SSL_CA")
        if ca_path:
            connect_args["ssl"] = {"ca": ca_path}

    return create_engine(
        parsed,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args=connect_args
    )



def verify_db_connection(target_engine=None) -> None:
    """Verify actual database connectivity with SELECT 1; raises on failure."""
    eng = engine if target_engine is None else target_engine
    with eng.connect() as connection:
        connection.execute(text("SELECT 1"))


engine = create_db_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
