"""Mots de passe, codes OTP, sessions et dépendances d'accès."""
import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, Header, HTTPException

from . import config
from .db import database, now

_N, _R, _P = 2 ** 14, 8, 5      # coût scrypt recommandé (environ 16 Mo de mémoire par essai)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, maxmem=2 ** 26)
    return f"scrypt${base64.b64encode(salt).decode()}${base64.b64encode(key).decode()}"


def check_password(password: str, stored: str) -> bool:
    _, salt, key = stored.split("$")
    got = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=_N, r=_R, p=_P, maxmem=2 ** 26)
    return hmac.compare_digest(got, base64.b64decode(key))


DUMMY_HASH = hash_password(secrets.token_hex(8))   # même durée de réponse quand l'adresse n'existe pas


def require_strong(password: str) -> None:
    if len(password) < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise HTTPException(422, "password_weak")


def clean_email(email: str) -> str:
    email = email.strip().lower()
    if not re.fullmatch(r"[^@\s,;:<>]+@[^@\s,;:<>]+\.[^@\s,;:<>.]{2,}", email):
        raise HTTPException(422, "email_invalid")
    return email


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def code_digest(token_hash: str, code: str) -> str:
    return hmac.new(config.OTP_SECRET.encode(), f"{token_hash}:{code}".encode(), hashlib.sha256).hexdigest()


def later(**delta) -> str:
    return (datetime.now(timezone.utc) + timedelta(**delta)).isoformat()


def is_admin(user) -> bool:
    return bool(user["is_admin"]) or user["email"] in config.ADMIN_EMAILS


def public_user(user) -> dict:
    keys = ("id", "email", "name", "phone", "language", "currency", "created_at")
    return {k: user[k] for k in keys} | {"is_admin": is_admin(user), "notify_email": bool(user["notify_email"])}


def bearer(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "sign_in_required")
    return digest(authorization[7:].strip())


def current_user(token_hash: str = Depends(bearer)):
    with database() as con:
        user = con.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>? AND u.is_active=1",
                           (token_hash, now())).fetchone()
    if user is None:
        raise HTTPException(401, "session_expired")
    return user


def admin_user(user=Depends(current_user)):
    if not is_admin(user):
        raise HTTPException(403, "admin_required")
    return user
