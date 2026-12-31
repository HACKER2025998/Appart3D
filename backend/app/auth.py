"""Comptes : inscription, connexion en deux étapes (mot de passe puis OTP), réinitialisation et profil."""
import hmac
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from . import config, mailer
from .db import database, now
from .security import (DUMMY_HASH, bearer, check_password, clean_email, code_digest, current_user, digest, hash_password, later,
                       public_user, require_strong)

router = APIRouter(prefix="/api/auth", tags=["accounts"])
Password = Field(min_length=1, max_length=128)
LANG = Field(default="en", max_length=5)


class Register(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=254)
    password: str = Password
    language: str = LANG


class Login(BaseModel):
    email: str = Field(max_length=254)
    password: str = Password


class Forgot(BaseModel):
    email: str = Field(max_length=254)


class Verify(BaseModel):
    challenge: str = Field(max_length=100)
    code: str = Field(pattern=r"^\d{6}$")


class Reset(Verify):
    password: str = Password


class Resend(BaseModel):
    challenge: str = Field(max_length=100)


class Profile(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    phone: str | None = Field(default=None, max_length=30, pattern=r"^[\d\s+().-]*$")
    language: str | None = Field(default=None, max_length=5)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    notify_email: bool | None = None


class ChangePassword(BaseModel):
    current: str = Password
    password: str = Password


class Confirm(BaseModel):
    password: str = Password


def start_challenge(user, purpose: str) -> dict:
    """Crée le code, l'envoie et renvoie le jeton d'étape que le navigateur présentera avec le code."""
    with database() as con:
        last = con.execute("SELECT MAX(sent_at) FROM challenges WHERE user_id=?", (user["id"],)).fetchone()[0]
    if last and datetime.now(timezone.utc) - datetime.fromisoformat(last) < timedelta(seconds=config.RESEND_SECONDS):
        raise HTTPException(429, "wait_before_resend")
    token, code = secrets.token_urlsafe(32), f"{secrets.randbelow(1_000_000):06d}"
    sent = mailer.send_code(user["email"], user["name"], code, user["language"])
    h = digest(token)
    with database(write=True) as con:
        con.execute("DELETE FROM challenges WHERE user_id=? OR expires_at<?", (user["id"], now()))
        con.execute("INSERT INTO challenges(token_hash,user_id,purpose,code_hash,expires_at,sent_at) VALUES(?,?,?,?,?,?)",
                    (h, user["id"], purpose, code_digest(h, code), later(minutes=config.OTP_MINUTES), now()))
    out = {"challenge": token, "email": user["email"], "email_sent": sent, "resend_in": config.RESEND_SECONDS}
    return out if sent else out | {"dev_code": code}


def consume(token: str, code: str, purposes: tuple[str, ...]):
    """Vérifie le code. L'échec est compté dans une transaction validée avant de renvoyer l'erreur."""
    h = digest(token)
    with database(write=True) as con:
        row = con.execute("SELECT * FROM challenges WHERE token_hash=? AND expires_at>?", (h, now())).fetchone()
        if row is None or row["purpose"] not in purposes:
            error = "code_expired"
        elif row["attempts"] >= config.OTP_MAX_TRIES:
            error = "code_locked"
        elif not hmac.compare_digest(row["code_hash"], code_digest(h, code)):
            con.execute("UPDATE challenges SET attempts=attempts+1 WHERE token_hash=?", (h,))
            error = "code_wrong"
        else:
            con.execute("DELETE FROM challenges WHERE token_hash=?", (h,))
            return con.execute("SELECT * FROM users WHERE id=? AND is_active=1", (row["user_id"],)).fetchone()
    raise HTTPException(400, error)


@router.post("/register")
def register(body: Register):
    email = clean_email(body.email)
    require_strong(body.password)
    hashed = hash_password(body.password)
    with database(write=True) as con:
        user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and (user["email_verified"] or not user["is_active"]):
            raise HTTPException(409, "email_taken")
        if user:    # inscription jamais confirmée : on la reprend
            con.execute("UPDATE users SET name=?,password_hash=?,language=? WHERE id=?", (body.name.strip(), hashed, body.language, user["id"]))
        else:
            con.execute("INSERT INTO users(email,name,password_hash,language,created_at) VALUES(?,?,?,?,?)", (email, body.name.strip(), hashed, body.language, now()))
        user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    return start_challenge(user, "register")


@router.post("/login")
def login(body: Login):
    email = clean_email(body.email)
    since = (datetime.now(timezone.utc) - timedelta(minutes=config.LOGIN_WINDOW_MINUTES)).isoformat()
    with database(write=True) as con:
        con.execute("DELETE FROM login_failures WHERE at<?", (since,))
        failures = con.execute("SELECT COUNT(*) FROM login_failures WHERE email=?", (email,)).fetchone()[0]
        user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if failures >= config.LOGIN_MAX_FAILURES:
        raise HTTPException(429, "too_many_attempts")
    ok = check_password(body.password, user["password_hash"] if user else DUMMY_HASH)
    if not ok or user is None:
        with database(write=True) as con:
            con.execute("INSERT INTO login_failures VALUES(?,?)", (email, now()))
        raise HTTPException(401, "bad_credentials")
    if not user["is_active"]:
        raise HTTPException(403, "account_disabled")
    return start_challenge(user, "login" if user["email_verified"] else "register")


@router.post("/verify")
def verify(body: Verify, user_agent: str = Header(default="")):
    user = consume(body.challenge, body.code, ("login", "register"))
    if user is None:
        raise HTTPException(403, "account_disabled")
    token = secrets.token_urlsafe(36)
    with database(write=True) as con:
        con.execute("DELETE FROM login_failures WHERE email=?", (user["email"],))
        con.execute("DELETE FROM sessions WHERE expires_at<?", (now(),))
        con.execute("UPDATE users SET email_verified=1,last_login=? WHERE id=?", (now(), user["id"]))
        # sur un poste de test sans ADMIN_EMAILS, le tout premier compte vérifié devient administrateur
        if config.APP_ENV == "development" and not config.ADMIN_EMAILS:
            con.execute("UPDATE users SET is_admin=1 WHERE id=? AND NOT EXISTS (SELECT 1 FROM users WHERE is_admin=1 OR (email_verified=1 AND id<>?))", (user["id"], user["id"]))
            user = con.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
        con.execute("INSERT INTO sessions(token_hash,user_id,expires_at,created_at,agent) VALUES(?,?,?,?,?)",
                    (digest(token), user["id"], later(days=config.SESSION_DAYS), now(), user_agent[:200]))
    return {"token": token, "user": public_user(user)}


@router.post("/resend")
def resend(body: Resend):
    with database() as con:
        row = con.execute("SELECT c.purpose, u.* FROM challenges c JOIN users u ON u.id=c.user_id WHERE c.token_hash=?", (digest(body.challenge),)).fetchone()
    if row is None:
        raise HTTPException(400, "code_expired")
    return start_challenge(row, row["purpose"])


@router.post("/forgot")
def forgot(body: Forgot):
    email = clean_email(body.email)
    with database() as con:
        user = con.execute("SELECT * FROM users WHERE email=? AND is_active=1", (email,)).fetchone()
    if user:
        return start_challenge(user, "reset")
    # réponse identique pour ne pas révéler si l'adresse possède un compte
    return {"challenge": secrets.token_urlsafe(32), "email": email, "email_sent": True, "resend_in": config.RESEND_SECONDS}


@router.post("/reset")
def reset(body: Reset):
    require_strong(body.password)
    user = consume(body.challenge, body.code, ("reset",))
    if user is None:
        raise HTTPException(403, "account_disabled")
    with database(write=True) as con:
        con.execute("UPDATE users SET password_hash=?,email_verified=1 WHERE id=?", (hash_password(body.password), user["id"]))
        con.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        con.execute("DELETE FROM login_failures WHERE email=?", (user["email"],))
    return {"ok": True}


@router.get("/me")
def me(user=Depends(current_user)):
    return public_user(user)


@router.patch("/me")
def update_me(body: Profile, user=Depends(current_user)):
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    with database(write=True) as con:
        for key, value in changes.items():       # noms de colonnes fixés par le modèle Profile
            con.execute(f"UPDATE users SET {key}=? WHERE id=?", (value, user["id"]))
        return public_user(con.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


@router.post("/password")
def change_password(body: ChangePassword, user=Depends(current_user), token_hash: str = Depends(bearer)):
    if not check_password(body.current, user["password_hash"]):
        raise HTTPException(400, "current_password_wrong")
    require_strong(body.password)
    with database(write=True) as con:
        con.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(body.password), user["id"]))
        con.execute("DELETE FROM sessions WHERE user_id=? AND token_hash<>?", (user["id"], token_hash))
    return {"ok": True}


@router.get("/sessions")
def sessions(user=Depends(current_user), token_hash: str = Depends(bearer)):
    with database() as con:
        rows = con.execute("SELECT * FROM sessions WHERE user_id=? AND expires_at>? ORDER BY created_at DESC", (user["id"], now())).fetchall()
    return [{"agent": r["agent"], "created_at": r["created_at"], "current": r["token_hash"] == token_hash} for r in rows]


@router.post("/logout")
def logout(everywhere: bool = False, user=Depends(current_user), token_hash: str = Depends(bearer)):
    with database(write=True) as con:
        if everywhere:
            con.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        else:
            con.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash,))
    return {"ok": True}


@router.post("/delete")
def delete_account(body: Confirm, user=Depends(current_user)):
    if not check_password(body.password, user["password_hash"]):
        raise HTTPException(400, "current_password_wrong")
    with database(write=True) as con:
        today = datetime.now(timezone.utc).date().isoformat()
        if con.execute("SELECT 1 FROM bookings WHERE user_id=? AND status='confirmed' AND end_date>=?", (user["id"], today)).fetchone():
            raise HTTPException(409, "upcoming_bookings")
        try:
            con.execute("DELETE FROM users WHERE id=?", (user["id"],))
        except sqlite3.IntegrityError as error:
            raise HTTPException(409, "upcoming_bookings") from error
    return {"ok": True}
