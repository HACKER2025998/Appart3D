"""Réservations du client, paiement simulé et avis après séjour."""
import secrets
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from . import mailer
from .catalog import busy_ranges, check_dates, get_home, hold_limit, quote
from .db import database, notify, now
from .security import current_user

router = APIRouter(prefix="/api", tags=["bookings"])
SELECT = ("SELECT b.*,p.name AS property_name,p.slug,p.city,p.country,json_extract(p.photos,'$[0]') AS photo,pay.reference AS payment_reference,pay.method AS payment_method,"
          "(SELECT rating FROM reviews r WHERE r.booking_id=b.id) AS my_rating FROM bookings b JOIN properties p ON p.id=b.property_id LEFT JOIN payments pay ON pay.booking_id=b.id ")


class NewBooking(BaseModel):
    property_id: int
    start: date
    end: date
    guests: int = Field(ge=1, le=32)
    note: str = Field(default="", max_length=500)


class Payment(BaseModel):
    method: str = Field(pattern=r"^(card|mobile_money|bank)$")


class Review(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)


def own(con, booking_id: int, user):
    row = con.execute(SELECT + "WHERE b.id=? AND b.user_id=?", (booking_id, user["id"])).fetchone()
    if row is None:
        raise HTTPException(404, "booking_not_found")
    return row


def view(row) -> dict:
    out = dict(row)
    if out["status"] == "pending" and out["created_at"] <= hold_limit():
        out["status"] = "expired"
    return out


@router.post("/bookings", status_code=201)
def create(body: NewBooking, user=Depends(current_user)):
    nights = check_dates(body.start, body.end)
    with database(write=True) as con:       # verrou pris avant la vérification : pas de double réservation
        home = get_home(con, str(body.property_id))
        if body.guests > home["guests"]:
            raise HTTPException(422, "too_many_guests")
        # un nouveau choix de dates remplace le panier non payé du même client
        con.execute("UPDATE bookings SET status='cancelled' WHERE user_id=? AND property_id=? AND status='pending'", (user["id"], home["id"]))
        if busy_ranges(con, home["id"], body.start.isoformat(), body.end.isoformat()):
            raise HTTPException(409, "dates_taken")
        price = quote(home, nights)
        cur = con.execute("INSERT INTO bookings(reference,user_id,property_id,start_date,end_date,guests,nights,rate,subtotal_cents,fee_cents,total_cents,note,created_at) "
                          "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          ("A3D-" + secrets.token_hex(4).upper(), user["id"], home["id"], body.start.isoformat(), body.end.isoformat(), body.guests, nights,
                           price["rate"], price["subtotal_cents"], price["fee_cents"], price["total_cents"], body.note.strip(), now()))
        return view(own(con, cur.lastrowid, user))


@router.get("/bookings")
def mine(user=Depends(current_user)):
    with database() as con:
        return [view(r) for r in con.execute(SELECT + "WHERE b.user_id=? ORDER BY b.id DESC", (user["id"],))]


@router.get("/bookings/{booking_id}")
def one(booking_id: int, user=Depends(current_user)):
    with database() as con:
        return view(own(con, booking_id, user))


@router.post("/bookings/{booking_id}/pay")
def pay(booking_id: int, body: Payment, tasks: BackgroundTasks, user=Depends(current_user)):
    """Paiement FICTIF : aucune donnée bancaire n'arrive ici et rien n'est débité."""
    with database(write=True) as con:
        b = view(own(con, booking_id, user))
        if b["status"] == "confirmed":
            raise HTTPException(409, "already_paid")
        if b["status"] != "pending":
            raise HTTPException(409, "checkout_expired")
        if busy_ranges(con, b["property_id"], b["start_date"], b["end_date"], skip=b["id"]):
            raise HTTPException(409, "dates_taken")
        con.execute("INSERT INTO payments(booking_id,amount_cents,method,status,reference,created_at) VALUES(?,?,?,?,?,?)",
                    (b["id"], b["total_cents"], body.method, "simulated", "SIM-" + secrets.token_hex(5).upper(), now()))
        con.execute("UPDATE bookings SET status='confirmed' WHERE id=?", (b["id"],))
        notify(con, user["id"], "booking_confirmed", home=b["property_name"], start=b["start_date"], booking=b["id"])
        b = view(own(con, booking_id, user))
    if user["notify_email"]:
        tasks.add_task(mailer.send_receipt, user["email"], user["name"], b)
    return b


@router.post("/bookings/{booking_id}/cancel")
def cancel(booking_id: int, user=Depends(current_user)):
    with database(write=True) as con:
        b = own(con, booking_id, user)
        if b["status"] not in ("pending", "confirmed") or b["start_date"] <= date.today().isoformat():
            raise HTTPException(409, "cannot_cancel")
        con.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (b["id"],))
        con.execute("UPDATE payments SET status='simulated_refund' WHERE booking_id=?", (b["id"],))
        notify(con, user["id"], "booking_cancelled", home=b["property_name"], start=b["start_date"], booking=b["id"])
        return view(own(con, booking_id, user))


@router.post("/bookings/{booking_id}/review", status_code=201)
def review(booking_id: int, body: Review, user=Depends(current_user)):
    with database(write=True) as con:
        b = own(con, booking_id, user)
        if b["status"] != "confirmed" or b["end_date"] > date.today().isoformat():
            raise HTTPException(409, "review_after_stay")
        if b["my_rating"]:
            raise HTTPException(409, "already_reviewed")
        con.execute("INSERT INTO reviews(booking_id,user_id,property_id,rating,comment,created_at) VALUES(?,?,?,?,?,?)",
                    (b["id"], user["id"], b["property_id"], body.rating, body.comment.strip(), now()))
    return {"ok": True}
