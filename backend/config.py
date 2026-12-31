import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy.engine import URL, make_url

BACKEND_DIR = Path(__file__).resolve().parent
ENV_FILE = BACKEND_DIR / ".env"

# Explicitly load backend/.env so frontend root .env remains strictly separate.
#load_dotenv(dotenv_path=ENV_FILE, override=True)
load_dotenv(dotenv_path=ENV_FILE, override=False)
_PLACEHOLDER_PASSWORDS = {
    "YOUR_URL_ENCODED_PASSWORD",
    "YOUR_MYSQL_PASSWORD",
    "YOUR_RAW_PASSWORD",
    "YOUR_PASSWORD",
}

DB_DRIVER = os.getenv("DB_DRIVER", "mysql+pymysql").strip() or "mysql+pymysql"
DB_HOST = os.getenv("DB_HOST", "localhost").strip() or "localhost"
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root").strip() or "root"
DB_NAME = os.getenv("DB_NAME", "metaequiv").strip() or "metaequiv"
DB_PASSWORD = os.getenv("DB_PASSWORD")


def build_database_url() -> URL:
    """Safely build the SQLAlchemy URL using URL.create() from backend/.env.

    Prefers explicit DB_* variables so passwords with special characters
    (@, #, %, &, /, :, etc.) never require manual URL encoding.
    Falls back to DATABASE_URL only if DB_PASSWORD is not set.
    """
    if DB_PASSWORD is not None and DB_PASSWORD != "":
        if DB_PASSWORD in _PLACEHOLDER_PASSWORDS:
            raise RuntimeError(
                f"DB_PASSWORD in {ENV_FILE} is still set to a placeholder value. "
                "Replace it locally with your actual MySQL password."
            )
        return URL.create(
            drivername=DB_DRIVER,
            username=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
        )

    raw_url = os.getenv("DATABASE_URL", "").strip()
    if raw_url:
        parsed = make_url(raw_url)
        if parsed.password in _PLACEHOLDER_PASSWORDS:
            raise RuntimeError(
                f"DATABASE_URL in {ENV_FILE} still contains a placeholder password. "
                "Set DB_PASSWORD (recommended) or update DATABASE_URL locally."
            )
        return URL.create(
            drivername=parsed.drivername,
            username=parsed.username,
            password=parsed.password,
            host=parsed.host,
            port=parsed.port,
            database=parsed.database,
            query=parsed.query,
        )

    raise RuntimeError(
        f"Database credentials are missing in {ENV_FILE}. "
        "Configure DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, and DB_NAME "
        "(or DATABASE_URL) locally before starting the backend."
    )


def get_masked_database_url() -> str:
    """Return the configured database URL with the password redacted."""
    return build_database_url().render_as_string(hide_password=True)


DATABASE_URL = build_database_url()
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "metaequiv-dev-secret-change-in-production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
