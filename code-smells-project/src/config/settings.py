import logging
import os
import secrets
from dataclasses import dataclass

logger = logging.getLogger(__name__)


def _bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class Settings:
    secret_key: str
    debug: bool
    host: str
    port: int
    database_path: str
    token_max_age: int
    cors_origins: str
    ambiente: str


def load_settings() -> Settings:
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning("SECRET_KEY not set; using a random ephemeral key (tokens expire on restart)")
    return Settings(
        secret_key=secret_key,
        debug=_bool("FLASK_DEBUG", False),
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        database_path=os.environ.get("DATABASE_PATH", "loja.db"),
        token_max_age=int(os.environ.get("TOKEN_MAX_AGE", "3600")),
        cors_origins=os.environ.get("CORS_ORIGINS", "*"),
        ambiente=os.environ.get("APP_ENV", "producao"),
    )
