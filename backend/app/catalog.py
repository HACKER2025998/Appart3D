"""Catalogue public : logements, disponibilités, avis, favoris et messages."""
import json
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from . import config
from .db import database, now
from .security import clean_email, current_user

router = APIRouter(prefix="/api", tags=["catalogue"])
RATING = ("(SELECT ROUND(AVG(rating),2) FROM reviews r WHERE r.property_id=p.id) AS rating,"
          "(SELECT COUNT(*) FROM reviews r WHERE r.property_id=p.id) AS review_count")


def hold_limit() -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=config.HOLD_MINUTES)).isoformat()


def as_home(row) -> dict:
    home = dict(row)
    for key in ("photos", "amenities", "description"):
        home[key] = json.loads(home[key])
    home["is_active"] = bool(home["is_active"])
    return home


def busy_ranges(con, property_id: int, start: str = "0000", end: str = "9999", skip: int = 0) -> list[dict]:
    """Périodes occupées qui chevauchent [start, end[ : séjours payés, paiements en cours et blocages de l'admin."""
    rows = con.execute(
        "SELECT start_date,end_date FROM bookings WHERE property_id=? AND id<>? AND (status='confirmed' OR (status='pending' AND created_at>?)) AND start_date<? AND end_date>? "
        "UNION ALL SELECT start_date,end_date FROM blocks WHERE property_id=? AND start_date<? AND end_date>? ORDER BY 1",
        (property_id, skip, hold_limit(), end, start, property_id, end, start)).fetchall()
    return [dict(r) for r in rows]


def check_dates(start: date, end: date) -> int:
    nights = (end - start).days
    if start < date.today():
        raise HTTPException(422, "date_past")
    if nights < 1:
        raise HTTPException(422, "date_order")
    if nights > 730:
        raise HTTPException(422, "stay_too_long")
    return nights


def quote(home, nights: int) -> dict:
    """Prix : à la nuit, ou au prorata du loyer mensuel dès 28 nuits. Tout est en centimes entiers."""
    monthly = nights >= config.MONTHLY_FROM
    subtotal = round(home["price_month"] * 100 * nights / 30) if monthly else home["price_night"] * 100 * nights
    fee = round(subtotal * config.SERVICE_RATE)
    return {"nights": nights, "rate": "month" if monthly else "night", "subtotal_cents": subtotal, "fee_cents": fee, "total_cents": subtotal + fee}


def get_home(con, key: str):
    row = con.execute(f"SELECT p.*,{RATING} FROM properties p WHERE (p.slug=? OR p.id=?) AND p.is_active=1", (key, key if key.isdigit() else -1)).fetchone()
    if row is None:
        raise HTTPException(404, "home_not_found")
    return row


@router.get("/homes")
def homes(start: date | None = None, end: date | None = None):
    if (start is None) != (end is None):
        raise HTTPException(422, "dates_both")
    if start:
        check_dates(start, end)
    with database() as con:
        rows = con.execute(f"SELECT p.*,{RATING} FROM properties p WHERE p.is_active=1 ORDER BY p.id").fetchall()
        if start:
            rows = [r for r in rows if not busy_ranges(con, r["id"], start.isoformat(), end.isoformat())]
    return [as_home(r) for r in rows]


@router.get("/homes/{key}")
def home(key: str):
    with database() as con:
        row = get_home(con, key)
        reviews = con.execute("SELECT r.rating,r.comment,r.created_at,u.name FROM reviews r JOIN users u ON u.id=r.user_id WHERE property_id=? ORDER BY r.id DESC LIMIT 50", (row["id"],)).fetchall()
        return as_home(row) | {"busy": busy_ranges(con, row["id"], date.today().isoformat()),
                               "reviews": [dict(r) | {"name": r["name"].split()[0]} for r in reviews]}


@router.get("/homes/{key}/quote")
def home_quote(key: str, start: date, end: date):
    nights = check_dates(start, end)
    with database() as con:
        row = get_home(con, key)
        return quote(row, nights) | {"available": not busy_ranges(con, row["id"], start.isoformat(), end.isoformat())}


@router.get("/favorites")
def favorites(user=Depends(current_user)):
    with database() as con:
        return [r[0] for r in con.execute("SELECT property_id FROM favorites WHERE user_id=?", (user["id"],))]


@router.put("/favorites/{property_id}")
def add_favorite(property_id: int, user=Depends(current_user)):
    with database(write=True) as con:
        get_home(con, str(property_id))
        con.execute("INSERT OR IGNORE INTO favorites VALUES(?,?)", (user["id"], property_id))
    return {"ok": True}


@router.delete("/favorites/{property_id}")
def remove_favorite(property_id: int, user=Depends(current_user)):
    with database(write=True) as con:
        con.execute("DELETE FROM favorites WHERE user_id=? AND property_id=?", (user["id"], property_id))
    return {"ok": True}


class Message(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=254)
    body: str = Field(min_length=5, max_length=2000)
    property_id: int | None = None


@router.post("/messages", status_code=201)
def send_message(body: Message):
    with database(write=True) as con:
        if con.execute("SELECT COUNT(*) FROM messages WHERE email=? AND created_at>?", (body.email.strip().lower(), hold_limit())).fetchone()[0] >= 5:
            raise HTTPException(429, "too_many_attempts")
        con.execute("INSERT INTO messages(name,email,body,property_id,created_at) VALUES(?,?,?,?,?)",
                    (body.name.strip(), clean_email(body.email), body.body.strip(), body.property_id, now()))
    return {"ok": True}


@router.get("/notifications")
def notifications(user=Depends(current_user)):
    with database() as con:
        rows = con.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 30", (user["id"],)).fetchall()
    return [{"id": r["id"], "kind": r["kind"], "data": json.loads(r["data"]), "is_read": bool(r["is_read"]), "created_at": r["created_at"]} for r in rows]


@router.post("/notifications/read")
def read_notifications(user=Depends(current_user)):
    with database(write=True) as con:
        con.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (user["id"],))
    return {"ok": True}
