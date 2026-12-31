"""Administration : tableau de bord, logements, calendrier, réservations, clients et messages."""
import json
import re
import secrets
import sqlite3
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from . import config
from .catalog import RATING, as_home, busy_ranges
from .bookings import SELECT, view
from .db import database, notify, now
from .security import admin_user, digest, is_admin, later

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_user)])


class Home(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    type: str = Field(pattern=r"^(apartment|loft|villa)$")
    city: str = Field(min_length=2, max_length=80)
    country: str = Field(min_length=2, max_length=80)
    address: str = Field(default="", max_length=160)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    price_night: int = Field(ge=1, le=100_000)
    price_month: int = Field(ge=1, le=1_000_000)
    area: int = Field(ge=8, le=5000)
    beds: int = Field(ge=0, le=20)
    baths: int = Field(ge=0, le=20)
    guests: int = Field(ge=1, le=32)
    tag: str = Field(default="", max_length=30)
    description: dict[str, str] = {}
    amenities: list[str] = []
    photos: list[str] = Field(default=[], max_length=30)
    tour: str = Field(default="", pattern=r"^[a-z0-9-]*$", max_length=60)
    is_active: bool = True


class UserEdit(BaseModel):
    is_active: bool | None = None
    is_admin: bool | None = None


class BookingEdit(BaseModel):
    status: str = Field(pattern=r"^(confirmed|cancelled)$")


class Block(BaseModel):
    start: date
    end: date
    reason: str = Field(default="", max_length=120)


def columns(body: Home) -> dict:
    data = body.model_dump()
    if any(not re.match(r"^/(homes|media)/[\w./-]+$", p) or ".." in p for p in data["photos"]):
        raise HTTPException(422, "photo_invalid")
    return data | {k: json.dumps(data[k], ensure_ascii=False) for k in ("description", "amenities", "photos")}


@router.get("/stats")
def stats():
    today = date.today()
    first = today.replace(day=1)
    months = []
    for _ in range(12):
        months.insert(0, first.isoformat()[:7])
        first = (first - timedelta(days=1)).replace(day=1)
    with database() as con:
        one = lambda q, *a: con.execute(q, a).fetchone()[0] or 0
        revenue = dict(con.execute("SELECT substr(created_at,1,7),SUM(total_cents) FROM bookings WHERE status='confirmed' GROUP BY 1").fetchall())
        active = one("SELECT COUNT(*) FROM properties WHERE is_active=1")
        return {
            "revenue_cents": one("SELECT SUM(total_cents) FROM bookings WHERE status='confirmed'"),
            "bookings": one("SELECT COUNT(*) FROM bookings WHERE status='confirmed'"),
            "clients": one("SELECT COUNT(*) FROM users WHERE email_verified=1"),
            "homes": active, "messages": one("SELECT COUNT(*) FROM messages WHERE is_done=0"),
            "occupied": one("SELECT COUNT(DISTINCT property_id) FROM bookings WHERE status='confirmed' AND start_date<=? AND end_date>?", today.isoformat(), today.isoformat()),
            "arrivals": [view(r) for r in con.execute(SELECT + "WHERE b.status='confirmed' AND b.start_date>=? ORDER BY b.start_date LIMIT 5", (today.isoformat(),))],
            "months": [{"month": m, "cents": revenue.get(m, 0)} for m in months],
        }


@router.get("/homes")
def homes():
    with database() as con:
        rows = con.execute(f"SELECT p.*,{RATING} FROM properties p ORDER BY p.id").fetchall()
        return [as_home(r) | {"busy": busy_ranges(con, r["id"], date.today().isoformat()),
                              "blocks": [dict(b) for b in con.execute("SELECT * FROM blocks WHERE property_id=? ORDER BY start_date", (r["id"],))]} for r in rows]


@router.post("/homes", status_code=201)
def create_home(body: Home):
    data = columns(body)
    base = re.sub(r"[^a-z0-9]+", "-", body.name.lower()).strip("-") or "home"
    data |= {"slug": f"{base}-{secrets.token_hex(2)}", "created_at": now()}
    with database(write=True) as con:
        con.execute(f"INSERT INTO properties({','.join(data)}) VALUES({','.join('?' * len(data))})", tuple(data.values()))
    return {"slug": data["slug"]}


@router.put("/homes/{home_id}")
def update_home(home_id: int, body: Home):
    data = columns(body)
    with database(write=True) as con:
        cur = con.execute(f"UPDATE properties SET {','.join(k + '=?' for k in data)} WHERE id=?", (*data.values(), home_id))
        if not cur.rowcount:
            raise HTTPException(404, "home_not_found")
    return {"ok": True}


@router.delete("/homes/{home_id}")
def delete_home(home_id: int):
    with database(write=True) as con:
        try:
            con.execute("DELETE FROM properties WHERE id=?", (home_id,))
        except sqlite3.IntegrityError as error:     # l'historique des réservations doit survivre : masquer à la place
            raise HTTPException(409, "home_has_bookings") from error
    return {"ok": True}


@router.post("/homes/{home_id}/blocks", status_code=201)
def add_block(home_id: int, body: Block):
    if body.end <= body.start:
        raise HTTPException(422, "date_order")
    with database(write=True) as con:
        if busy_ranges(con, home_id, body.start.isoformat(), body.end.isoformat()):
            raise HTTPException(409, "dates_taken")
        con.execute("INSERT INTO blocks(property_id,start_date,end_date,reason) VALUES(?,?,?,?)", (home_id, body.start.isoformat(), body.end.isoformat(), body.reason))
    return {"ok": True}


@router.delete("/blocks/{block_id}")
def delete_block(block_id: int):
    with database(write=True) as con:
        con.execute("DELETE FROM blocks WHERE id=?", (block_id,))
    return {"ok": True}


@router.post("/photos", status_code=201)
async def upload(request: Request):
    """Reçoit le fichier brut dans le corps de la requête. Le type est lu dans les premiers octets, pas dans son nom."""
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > 8 * 1024 * 1024:
            raise HTTPException(413, "photo_too_big")
    kind = ("jpg" if data[:3] == b"\xff\xd8\xff" else "png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None)
    if not kind:
        raise HTTPException(415, "photo_invalid")
    name = f"{secrets.token_hex(12)}.{kind}"
    (config.MEDIA_DIR / name).write_bytes(data)
    return {"url": f"/media/{name}"}


@router.get("/bookings")
def bookings():
    with database() as con:
        sql = SELECT.replace("SELECT b.*", "SELECT b.*,u.name AS client,u.email", 1).replace("LEFT JOIN", "JOIN users u ON u.id=b.user_id LEFT JOIN", 1)
        return [view(r) for r in con.execute(sql + "ORDER BY b.id DESC LIMIT 500")]


@router.patch("/bookings/{booking_id}")
def edit_booking(booking_id: int, body: BookingEdit):
    with database(write=True) as con:
        b = con.execute(SELECT + "WHERE b.id=?", (booking_id,)).fetchone()
        if b is None:
            raise HTTPException(404, "booking_not_found")
        if body.status == "confirmed" and busy_ranges(con, b["property_id"], b["start_date"], b["end_date"], skip=b["id"]):
            raise HTTPException(409, "dates_taken")
        con.execute("UPDATE bookings SET status=? WHERE id=?", (body.status, booking_id))
        notify(con, b["user_id"], f"booking_{body.status}", home=b["property_name"], start=b["start_date"], booking=b["id"])
    return {"ok": True}


@router.get("/users")
def users():
    with database() as con:
        rows = con.execute("SELECT u.*,COUNT(b.id) AS bookings,COALESCE(SUM(CASE WHEN b.status='confirmed' THEN b.total_cents END),0) AS spent_cents "
                           "FROM users u LEFT JOIN bookings b ON b.user_id=u.id GROUP BY u.id ORDER BY u.id DESC").fetchall()
    keys = ("id", "email", "name", "phone", "created_at", "last_login", "bookings", "spent_cents")
    return [{k: r[k] for k in keys} | {"is_active": bool(r["is_active"]), "verified": bool(r["email_verified"]), "is_admin": is_admin(r)} for r in rows]


@router.patch("/users/{user_id}")
def edit_user(user_id: int, body: UserEdit, admin=Depends(admin_user)):
    if user_id == admin["id"]:
        raise HTTPException(422, "not_yourself")
    with database(write=True) as con:
        for key, value in body.model_dump(exclude_none=True).items():
            con.execute(f"UPDATE users SET {key}=? WHERE id=?", (int(value), user_id))
        if body.is_active is False:
            con.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
    return {"ok": True}


@router.delete("/users/{user_id}")
def delete_user(user_id: int, admin=Depends(admin_user)):
    if user_id == admin["id"]:
        raise HTTPException(422, "not_yourself")
    with database(write=True) as con:
        if con.execute("SELECT 1 FROM bookings WHERE user_id=? AND status='confirmed' AND end_date>=?", (user_id, date.today().isoformat())).fetchone():
            raise HTTPException(409, "upcoming_bookings")
        con.execute("DELETE FROM users WHERE id=?", (user_id,))
    return {"ok": True}


@router.get("/messages")
def messages():
    with database() as con:
        return [dict(r) for r in con.execute("SELECT m.*,p.name AS home FROM messages m LEFT JOIN properties p ON p.id=m.property_id ORDER BY is_done,m.id DESC LIMIT 300")]


@router.post("/messages/{message_id}/done")
def message_done(message_id: int):
    with database(write=True) as con:
        con.execute("UPDATE messages SET is_done=1-is_done WHERE id=?", (message_id,))
    return {"ok": True}


@router.post("/ticket")
def ticket(admin=Depends(admin_user)):
    """Ouvre le back-office Django : ticket valable une minute et une seule fois."""
    token = secrets.token_urlsafe(32)
    with database(write=True) as con:
        con.execute("DELETE FROM tickets WHERE expires_at<?", (now(),))
        con.execute("INSERT INTO tickets VALUES(?,?,?)", (digest(token), admin["id"], later(minutes=1)))
    return {"url": f"{config.BACKOFFICE_URL}/enter/?ticket={token}"}
