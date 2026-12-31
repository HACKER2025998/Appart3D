"""Réglages lus une seule fois depuis l'environnement (.env chargé par Docker Compose)."""
import os
from pathlib import Path


def _flag(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


APP_ENV = os.getenv("APP_ENV", "development").lower()
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "./data/appart3d_v2.sqlite3"))
MEDIA_DIR = Path(os.getenv("MEDIA_DIR", str(DATABASE_PATH.parent / "media")))
OTP_SECRET = os.getenv("OTP_HASH_SECRET", "") or "local-development-secret-change-me"
ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587") or 587)
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "").strip() or SMTP_USER
SMTP_USE_SSL = _flag("SMTP_USE_SSL")
BACKOFFICE_URL = os.getenv("BACKOFFICE_URL", "http://localhost:8001")

OTP_MINUTES = 10          # durée de vie d'un code
OTP_MAX_TRIES = 5         # erreurs admises avant de devoir en redemander un
RESEND_SECONDS = 30       # délai minimal entre deux e-mails
SESSION_DAYS = 14
LOGIN_WINDOW_MINUTES = 15
LOGIN_MAX_FAILURES = 8    # échecs de mot de passe par adresse dans la fenêtre
HOLD_MINUTES = 30         # une réservation non payée bloque les dates pendant ce délai
MONTHLY_FROM = 28         # à partir de 28 nuits, le tarif mensuel s'applique
SERVICE_RATE = 0.08       # frais de service
