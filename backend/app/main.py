"""API locale pour les comptes par OTP, les réservations et le paiement simulé."""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets
import smtplib
import sqlite3
import ssl
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Iterator

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

LOGGER = logging.getLogger("appart3d")
DATABASE_PATH = os.getenv("DATABASE_PATH", "./data/appart3d.sqlite3")
APP_ENV = os.getenv("APP_ENV", "development").lower()
OTP_HASH_SECRET = os.getenv("OTP_HASH_SECRET", "local-development-secret-change-me")
OTP_TTL_MINUTES = 10
SESSION_DAYS = 30

PROPERTY_SEEDS = [
    (1, "The Palm House", "Canggu, Bali", "Villa", 185, 4.98, 124, 3, 2, 6, "Guest favourite", "photo-1600210492486-724fe5c67fb0", "sand", -8.6478, 115.1385),
    (2, "Casa Solana", "Uluwatu, Bali", "Villa", 240, 4.96, 89, 4, 3, 8, "Ocean view", "photo-1600607687939-ce8a6c25118c", "sage", -8.8172, 115.1074),
    (3, "The Sunday Loft", "Seminyak, Bali", "Apartment", 112, 4.91, 203, 2, 1, 4, "Design pick", "photo-1600566753086-00f18fb6b3ea", "clay", -8.6902, 115.1686),
    (4, "Villa Nusa", "Jimbaran, Bali", "Villa", 320, 5.0, 56, 4, 4, 8, "New & loved", "photo-1613490493576-7fde63acd811", "blue", -8.7901, 115.1608),
    (5, "Little Garden Stay", "Ubud, Bali", "Bungalow", 96, 4.94, 171, 1, 1, 2, "Hidden gem", "photo-1615874694520-474822394e73", "sage", -8.5069, 115.2625),
    (6, "Blue Horizon", "Sanur, Bali", "Apartment", 154, 4.89, 97, 2, 2, 4, "Near the beach", "photo-1600607687920-4e2a09cf159d", "blue", -8.6782, 115.2632),
]

app = FastAPI(title="Appart3D API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


class OtpRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)


class OtpVerify(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class BookingRequest(BaseModel):
    property_id: int
    start_date: date
    end_date: date
    guests: int = Field(ge=1, le=16)


class PaymentRequest(BaseModel):
    booking_id: int
    method: str = Field(default="demo-card", pattern=r"^(demo-card|demo-wallet)$")


class PropertyUpdate(BaseModel):
    price: int | None = Field(default=None, ge=1, le=100000)
    is_active: bool | None = None


class PropertyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    location: str = Field(min_length=2, max_length=120)
    type: str = Field(pattern=r"^(Villa|Apartment|Bungalow)$")
    price: int = Field(ge=1, le=100000)
    beds: int = Field(ge=1, le=20)
    baths: int = Field(ge=1, le=20)
    guests: int = Field(ge=1, le=32)
    image: str = Field(min_length=3, max_length=120)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class UserUpdate(BaseModel):
    is_active: bool


class BookingAdminUpdate(BaseModel):
    status: str = Field(pattern=r"^(confirmed|cancelled)$")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


@contextmanager
def database() -> Iterator[sqlite3.Connection]:
    path = Path(DATABASE_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    with database() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS otp_codes (
                email TEXT PRIMARY KEY,
                code_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                sent_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                property_id INTEGER NOT NULL,
                property_name TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                guests INTEGER NOT NULL,
                nights INTEGER NOT NULL,
                total_cents INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending_payment',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY,
                booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id),
                amount_cents INTEGER NOT NULL,
                method TEXT NOT NULL,
                status TEXT NOT NULL,
                reference TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS properties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                location TEXT NOT NULL,
                type TEXT NOT NULL,
                price INTEGER NOT NULL,
                rating REAL NOT NULL DEFAULT 5,
                reviews INTEGER NOT NULL DEFAULT 0,
                beds INTEGER NOT NULL,
                baths INTEGER NOT NULL,
                guests INTEGER NOT NULL,
                tag TEXT NOT NULL DEFAULT 'New stay',
                image TEXT NOT NULL,
                tone TEXT NOT NULL DEFAULT 'sand',
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );
            CREATE INDEX IF NOT EXISTS bookings_dates_idx
                ON bookings(property_id, start_date, end_date, status);
            """
        )
        user_columns = {row["name"] for row in connection.execute("PRAGMA table_info(users)")}
        if "is_active" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1")
        connection.executemany(
            "INSERT OR IGNORE INTO properties(id,name,location,type,price,rating,reviews,beds,baths,guests,tag,image,tone,latitude,longitude) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            PROPERTY_SEEDS,
        )


def is_admin_email(email: str) -> bool:
    admin_emails = {
        item.strip().lower()
        for item in os.getenv("ADMIN_EMAILS", "assihjoana@gmail.com").split(",")
        if item.strip()
    }
    return email.lower() in admin_emails


def clean_email(email: str) -> str:
    normalized = email.strip().lower()
    if "@" not in normalized or normalized.startswith("@") or normalized.endswith("@"):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    return normalized


def otp_digest(email: str, code: str) -> str:
    value = f"{email}:{code}".encode()
    return hmac.new(OTP_HASH_SECRET.encode(), value, hashlib.sha256).hexdigest()


def send_otp_email(email: str, code: str) -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    if not host:
        if APP_ENV == "development":
            LOGGER.warning("Development OTP for %s: %s", email, code)
            return False
        raise HTTPException(status_code=503, detail="Email delivery is not configured.")

    message = EmailMessage()
    message["Subject"] = "Your Appart3D sign-in code"
    message["From"] = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", "no-reply@appart3d.local"))
    message["To"] = email
    message.set_content(
        f"Your Appart3D verification code is {code}. It expires in {OTP_TTL_MINUTES} minutes."
    )
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "")
    password = os.getenv("SMTP_PASSWORD", "")
    try:
        if os.getenv("SMTP_USE_SSL", "false").lower() == "true":
            with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=10) as client:
                if user:
                    client.login(user, password)
                client.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=10) as client:
                client.starttls(context=ssl.create_default_context())
                if user:
                    client.login(user, password)
                client.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        LOGGER.exception("SMTP delivery failed")
        raise HTTPException(status_code=502, detail="The verification email could not be sent.") from error
    return True


def current_user(authorization: str | None = Header(default=None)) -> sqlite3.Row:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    token = authorization.removeprefix("Bearer ").strip()
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with database() as connection:
        row = connection.execute(
            "SELECT users.id, users.email FROM sessions JOIN users ON users.id=sessions.user_id "
            "WHERE sessions.token_hash=? AND sessions.expires_at>? AND users.is_active=1",
            (token_hash, now_utc().isoformat()),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Your session has expired. Sign in again.")
    return row


@app.on_event("startup")
def startup() -> None:
    initialize_database()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "appart3d-api"}


@app.post("/api/auth/request-otp")
def request_otp(payload: OtpRequest) -> dict[str, object]:
    email = clean_email(payload.email)
    with database() as connection:
        previous = connection.execute("SELECT sent_at FROM otp_codes WHERE email=?", (email,)).fetchone()
    if previous:
        last_sent = datetime.fromisoformat(previous["sent_at"])
        if now_utc() - last_sent < timedelta(seconds=30):
            raise HTTPException(status_code=429, detail="Wait 30 seconds before requesting another code.")
    code = f"{secrets.randbelow(1_000_000):06d}"
    sent = send_otp_email(email, code)
    with database() as connection:
        connection.execute(
            "INSERT INTO otp_codes(email, code_hash, expires_at, attempts, sent_at) VALUES(?,?,?,?,?) "
            "ON CONFLICT(email) DO UPDATE SET code_hash=excluded.code_hash, expires_at=excluded.expires_at, "
            "attempts=0, sent_at=excluded.sent_at",
            (
                email,
                otp_digest(email, code),
                (now_utc() + timedelta(minutes=OTP_TTL_MINUTES)).isoformat(),
                0,
                now_utc().isoformat(),
            ),
        )
    response: dict[str, object] = {"message": "Verification code sent.", "email_sent": sent}
    if APP_ENV == "development" and not sent:
        response["dev_code"] = code
    return response


@app.post("/api/auth/verify-otp")
def verify_otp(payload: OtpVerify) -> dict[str, object]:
    email = clean_email(payload.email)
    wrong_code = False
    token = ""
    user_id = 0
    with database() as connection:
        otp = connection.execute("SELECT * FROM otp_codes WHERE email=?", (email,)).fetchone()
        if otp is None or otp["expires_at"] < now_utc().isoformat():
            raise HTTPException(status_code=400, detail="The code is missing or expired. Request a new one.")
        if otp["attempts"] >= 5:
            raise HTTPException(status_code=429, detail="Too many attempts. Request a new code.")
        if not hmac.compare_digest(otp["code_hash"], otp_digest(email, payload.code)):
            connection.execute("UPDATE otp_codes SET attempts=attempts+1 WHERE email=?", (email,))
            wrong_code = True
        else:
            user = connection.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            if user is None:
                cursor = connection.execute(
                    "INSERT INTO users(email, created_at) VALUES(?,?)", (email, now_utc().isoformat())
                )
                user_id = cursor.lastrowid
            else:
                user_id = user["id"]
            token = secrets.token_urlsafe(36)
            connection.execute(
                "INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)",
                (
                    hashlib.sha256(token.encode()).hexdigest(),
                    user_id,
                    (now_utc() + timedelta(days=SESSION_DAYS)).isoformat(),
                ),
            )
            connection.execute("DELETE FROM otp_codes WHERE email=?", (email,))
    if wrong_code:
        raise HTTPException(status_code=400, detail="That code is not correct.")
    return {"token": token, "user": {"id": user_id, "email": email, "is_admin": is_admin_email(email)}}


@app.get("/api/auth/me")
def me(user: sqlite3.Row = Depends(current_user)) -> dict[str, object]:
    return {"id": user["id"], "email": user["email"], "is_admin": is_admin_email(user["email"])}


@app.post("/api/bookings")
def create_booking(payload: BookingRequest, user: sqlite3.Row = Depends(current_user)) -> dict[str, object]:
    with database() as connection:
        property_data = connection.execute(
            "SELECT id,name,price,guests,is_active FROM properties WHERE id=?", (payload.property_id,)
        ).fetchone()
    if property_data is None or not property_data["is_active"]:
        raise HTTPException(status_code=404, detail="This stay is not available.")
    if payload.guests > property_data["guests"]:
        raise HTTPException(status_code=422, detail="This stay does not have capacity for that many guests.")
    if payload.start_date < date.today():
        raise HTTPException(status_code=422, detail="Choose a check-in date from today onward.")
    if payload.end_date <= payload.start_date:
        raise HTTPException(status_code=422, detail="Check-out must be after check-in.")
    nights = (payload.end_date - payload.start_date).days
    if nights > 90:
        raise HTTPException(status_code=422, detail="A stay can be at most 90 nights.")
    total_cents = int(property_data["price"] * nights * 100)
    try:
        with database() as connection:
            conflict = connection.execute(
                "SELECT id FROM bookings WHERE property_id=? AND (status='confirmed' OR "
                "(status='pending_payment' AND created_at>?)) AND start_date < ? AND end_date > ? LIMIT 1",
                (
                    payload.property_id,
                    (now_utc() - timedelta(minutes=30)).isoformat(),
                    payload.end_date.isoformat(),
                    payload.start_date.isoformat(),
                ),
            ).fetchone()
            if conflict:
                raise HTTPException(status_code=409, detail="Those dates are no longer available.")
            cursor = connection.execute(
                "INSERT INTO bookings(user_id,property_id,property_name,start_date,end_date,guests,nights,total_cents,status,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    user["id"],
                    payload.property_id,
                    property_data["name"],
                    payload.start_date.isoformat(),
                    payload.end_date.isoformat(),
                    payload.guests,
                    nights,
                    total_cents,
                    "pending_payment",
                    now_utc().isoformat(),
                ),
            )
            booking_id = cursor.lastrowid
    except sqlite3.OperationalError as error:
        raise HTTPException(status_code=409, detail="Please retry the reservation.") from error
    return {
        "id": booking_id,
        "property_id": payload.property_id,
        "property_name": property_data["name"],
        "start_date": payload.start_date.isoformat(),
        "end_date": payload.end_date.isoformat(),
        "nights": nights,
        "guests": payload.guests,
        "total_cents": total_cents,
        "currency": "USD",
        "status": "pending_payment",
    }


@app.get("/api/bookings/me")
def my_bookings(user: sqlite3.Row = Depends(current_user)) -> list[dict[str, object]]:
    with database() as connection:
        rows = connection.execute(
            "SELECT * FROM bookings WHERE user_id=? ORDER BY start_date DESC", (user["id"],)
        ).fetchall()
    return [
        {
            "id": row["id"],
            "property_id": row["property_id"],
            "property_name": row["property_name"],
            "start_date": row["start_date"],
            "end_date": row["end_date"],
            "guests": row["guests"],
            "nights": row["nights"],
            "total_cents": row["total_cents"],
            "status": row["status"],
        }
        for row in rows
    ]


def admin_user(user: sqlite3.Row = Depends(current_user)) -> sqlite3.Row:
    if not is_admin_email(user["email"]):
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return user


@app.get("/api/properties")
def list_properties(
    start_date: date | None = None,
    end_date: date | None = None,
    guests: int = Query(default=1, ge=1, le=32),
) -> list[dict[str, object]]:
    if (start_date is None) != (end_date is None):
        raise HTTPException(status_code=422, detail="Choose both check-in and check-out dates.")
    if start_date and (start_date < date.today() or end_date <= start_date):
        raise HTTPException(status_code=422, detail="Choose a valid future date range.")
    with database() as connection:
        if start_date and end_date:
            rows = connection.execute(
                "SELECT properties.* FROM properties WHERE properties.is_active=1 AND properties.guests>=? "
                "AND NOT EXISTS (SELECT 1 FROM bookings WHERE bookings.property_id=properties.id "
                "AND (bookings.status='confirmed' OR (bookings.status='pending_payment' AND bookings.created_at>?)) "
                "AND bookings.start_date < ? AND bookings.end_date > ?) ORDER BY properties.id",
                (
                    guests,
                    (now_utc() - timedelta(minutes=30)).isoformat(),
                    end_date.isoformat(),
                    start_date.isoformat(),
                ),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM properties WHERE is_active=1 AND guests>=? ORDER BY id", (guests,)
            ).fetchall()
    return [dict(row) | {"is_active": bool(row["is_active"])} for row in rows]


@app.get("/api/admin/properties")
def admin_properties(_: sqlite3.Row = Depends(admin_user)) -> list[dict[str, object]]:
    with database() as connection:
        rows = connection.execute("SELECT * FROM properties ORDER BY id").fetchall()
    return [dict(row) | {"is_active": bool(row["is_active"])} for row in rows]


@app.patch("/api/admin/properties/{property_id}")
def update_property(
    property_id: int,
    payload: PropertyUpdate,
    _: sqlite3.Row = Depends(admin_user),
) -> dict[str, object]:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide a price or availability update.")
    assignments = ", ".join(f"{key}=?" for key in changes)
    values = [int(value) if key == "is_active" else value for key, value in changes.items()]
    with database() as connection:
        cursor = connection.execute(
            f"UPDATE properties SET {assignments} WHERE id=?", (*values, property_id)
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Property not found.")
        updated = connection.execute("SELECT * FROM properties WHERE id=?", (property_id,)).fetchone()
    return dict(updated) | {"is_active": bool(updated["is_active"])}


@app.post("/api/admin/properties", status_code=201)
def create_property(
    payload: PropertyCreate,
    _: sqlite3.Row = Depends(admin_user),
) -> dict[str, object]:
    with database() as connection:
        cursor = connection.execute(
            "INSERT INTO properties(name,location,type,price,beds,baths,guests,image,latitude,longitude) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                payload.name,
                payload.location,
                payload.type,
                payload.price,
                payload.beds,
                payload.baths,
                payload.guests,
                payload.image,
                payload.latitude,
                payload.longitude,
            ),
        )
        row = connection.execute("SELECT * FROM properties WHERE id=?", (cursor.lastrowid,)).fetchone()
    return dict(row) | {"is_active": bool(row["is_active"])}


@app.get("/api/admin/bookings")
def all_bookings(_: sqlite3.Row = Depends(admin_user)) -> list[dict[str, object]]:
    with database() as connection:
        rows = connection.execute(
            "SELECT bookings.*, users.email FROM bookings JOIN users ON users.id=bookings.user_id "
            "ORDER BY bookings.created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


@app.patch("/api/admin/bookings/{booking_id}")
def update_booking(
    booking_id: int,
    payload: BookingAdminUpdate,
    _: sqlite3.Row = Depends(admin_user),
) -> dict[str, object]:
    with database() as connection:
        cursor = connection.execute(
            "UPDATE bookings SET status=? WHERE id=?", (payload.status, booking_id)
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Reservation not found.")
        row = connection.execute(
            "SELECT bookings.*, users.email FROM bookings JOIN users ON users.id=bookings.user_id "
            "WHERE bookings.id=?",
            (booking_id,),
        ).fetchone()
    return dict(row)


@app.get("/api/admin/users")
def all_users(_: sqlite3.Row = Depends(admin_user)) -> list[dict[str, object]]:
    with database() as connection:
        rows = connection.execute(
            "SELECT users.id,users.email,users.created_at,users.is_active,COUNT(bookings.id) AS booking_count "
            "FROM users LEFT JOIN bookings ON bookings.user_id=users.id GROUP BY users.id ORDER BY users.created_at DESC"
        ).fetchall()
    return [dict(row) | {"is_active": bool(row["is_active"])} for row in rows]


@app.patch("/api/admin/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdate,
    admin: sqlite3.Row = Depends(admin_user),
) -> dict[str, object]:
    if user_id == admin["id"] and not payload.is_active:
        raise HTTPException(status_code=422, detail="You cannot disable your own administrator account.")
    with database() as connection:
        cursor = connection.execute(
            "UPDATE users SET is_active=? WHERE id=?", (int(payload.is_active), user_id)
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Client account not found.")
        row = connection.execute(
            "SELECT id,email,created_at,is_active FROM users WHERE id=?", (user_id,)
        ).fetchone()
    return dict(row) | {"is_active": bool(row["is_active"])}


@app.post("/api/payments/mock")
def mock_payment(payload: PaymentRequest, user: sqlite3.Row = Depends(current_user)) -> dict[str, object]:
    with database() as connection:
        booking = connection.execute(
            "SELECT * FROM bookings WHERE id=? AND user_id=?", (payload.booking_id, user["id"])
        ).fetchone()
        if booking is None:
            raise HTTPException(status_code=404, detail="Reservation not found.")
        if booking["status"] == "confirmed":
            raise HTTPException(status_code=409, detail="This reservation is already paid.")
        if booking["status"] != "pending_payment" or booking["created_at"] < (now_utc() - timedelta(minutes=30)).isoformat():
            raise HTTPException(status_code=409, detail="This checkout expired. Choose the dates again.")
        conflicting_booking = connection.execute(
            "SELECT id FROM bookings WHERE property_id=? AND id<>? AND status='confirmed' "
            "AND start_date < ? AND end_date > ? LIMIT 1",
            (
                booking["property_id"],
                booking["id"],
                booking["end_date"],
                booking["start_date"],
            ),
        ).fetchone()
        if conflicting_booking:
            raise HTTPException(status_code=409, detail="Those dates were booked while checkout was open.")
        reference = f"DEMO-{secrets.token_hex(5).upper()}"
        connection.execute(
            "INSERT INTO payments(booking_id,amount_cents,method,status,reference,created_at) VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(booking_id) DO UPDATE SET method=excluded.method,status=excluded.status,reference=excluded.reference,created_at=excluded.created_at",
            (
                booking["id"],
                booking["total_cents"],
                payload.method,
                "simulated_success",
                reference,
                now_utc().isoformat(),
            ),
        )
        connection.execute("UPDATE bookings SET status='confirmed' WHERE id=?", (booking["id"],))
    return {
        "status": "simulated_success",
        "reference": reference,
        "amount_cents": booking["total_cents"],
        "currency": "USD",
        "message": "Payment simulated locally. No money was charged.",
    }
