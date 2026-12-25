"""Настройки приложения. Секреты не хранятся в коде и в репозитории."""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv("VITALIS_DATABASE_URL", f"sqlite:///{(BASE_DIR / 'vitalis.db').as_posix()}")
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60 * 12
ADMIN_EMAIL = os.getenv("VITALIS_ADMIN_EMAIL", "admin@vitalis.kz")
# Демонстрационный пароль для защиты курсовой. Перед публикацией сайта его нужно сменить.
ADMIN_PASSWORD = os.getenv("VITALIS_ADMIN_PASSWORD", "Admin12345")


def _secret_key() -> str:
    """Ключ подписи JWT: из переменной окружения либо из локального файла."""
    if key := os.getenv("VITALIS_SECRET_KEY"):
        return key
    path = BASE_DIR / ".vitalis_secret"
    if not path.exists():
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


SECRET_KEY = _secret_key()
