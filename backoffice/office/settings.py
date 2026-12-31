"""Back-office Django : accès direct aux tables de l'application pour les administrateurs.

Deux bases : `default` (comptes et journal propres à Django) et `stays` (la base de FastAPI, dont le schéma reste géré par FastAPI).
"""
import os
import secrets
from pathlib import Path

DATA = Path(os.getenv("DATA_DIR", "/data"))
_key = DATA / "backoffice.key"
if not _key.exists():
    _key.write_text(secrets.token_urlsafe(50))
    _key.chmod(0o600)
SECRET_KEY = _key.read_text()
DEBUG = False
ALLOWED_HOSTS = os.getenv("BACKOFFICE_HOSTS", "localhost,127.0.0.1").split(",")
SITE_URL = os.getenv("SITE_URL", "http://localhost:5173")
INSTALLED_APPS = ["django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions", "django.contrib.messages",
                  "django.contrib.staticfiles", "office"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
              "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware",
              "django.contrib.messages.middleware.MessageMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware"]
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True, "OPTIONS": {"context_processors": [
    "django.template.context_processors.request", "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]}}]
ROOT_URLCONF = "office.urls"
WSGI_APPLICATION = "office.wsgi.application"
DATABASES = {
    "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": DATA / "backoffice.sqlite3"},
    "stays": {"ENGINE": "django.db.backends.sqlite3", "NAME": os.getenv("DATABASE_PATH", str(DATA / "appart3d_v2.sqlite3")), "OPTIONS": {"timeout": 15}},
}
DATABASE_ROUTERS = ["office.models.Router"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "/static/"
STATIC_ROOT = Path(__file__).parent.parent / "static"
SESSION_COOKIE_AGE = 3600          # une heure, puis il faut repasser par le site (mot de passe + OTP)
SESSION_COOKIE_NAME = "a3d_office"
CSRF_COOKIE_NAME = "a3d_office_csrf"
LANGUAGE_CODE = "en"
USE_TZ = True
