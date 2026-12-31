"""Connexion SQLite, schéma et données de départ."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL, phone TEXT NOT NULL DEFAULT '',
  password_hash TEXT NOT NULL, email_verified INTEGER NOT NULL DEFAULT 0, is_active INTEGER NOT NULL DEFAULT 1,
  is_admin INTEGER NOT NULL DEFAULT 0, language TEXT NOT NULL DEFAULT 'en', currency TEXT NOT NULL DEFAULT 'USD',
  notify_email INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, last_login TEXT);
-- Étape OTP en cours : inscription, connexion ou réinitialisation. Seuls des hachés sont conservés.
CREATE TABLE IF NOT EXISTS challenges (
  token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, purpose TEXT NOT NULL,
  code_hash TEXT NOT NULL, expires_at TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, sent_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL, created_at TEXT NOT NULL, agent TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS login_failures (email TEXT NOT NULL, at TEXT NOT NULL);
-- Tickets à usage unique qui ouvrent le back-office Django sans second mot de passe.
CREATE TABLE IF NOT EXISTS tickets (
  token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS properties (
  id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE, name TEXT NOT NULL, type TEXT NOT NULL,
  city TEXT NOT NULL, country TEXT NOT NULL, address TEXT NOT NULL DEFAULT '', latitude REAL NOT NULL, longitude REAL NOT NULL,
  price_night INTEGER NOT NULL, price_month INTEGER NOT NULL, area INTEGER NOT NULL, beds INTEGER NOT NULL, baths INTEGER NOT NULL,
  guests INTEGER NOT NULL, tag TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '{}', amenities TEXT NOT NULL DEFAULT '[]',
  photos TEXT NOT NULL DEFAULT '[]', tour TEXT NOT NULL DEFAULT '', is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS blocks (
  id INTEGER PRIMARY KEY AUTOINCREMENT, property_id INTEGER NOT NULL REFERENCES properties(id) ON DELETE CASCADE,
  start_date TEXT NOT NULL, end_date TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS bookings (
  id INTEGER PRIMARY KEY AUTOINCREMENT, reference TEXT NOT NULL UNIQUE, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  property_id INTEGER NOT NULL REFERENCES properties(id), start_date TEXT NOT NULL, end_date TEXT NOT NULL,
  guests INTEGER NOT NULL, nights INTEGER NOT NULL, rate TEXT NOT NULL, subtotal_cents INTEGER NOT NULL, fee_cents INTEGER NOT NULL,
  total_cents INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'pending', note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS bookings_dates ON bookings(property_id, status, start_date, end_date);
CREATE TABLE IF NOT EXISTS payments (
  id INTEGER PRIMARY KEY AUTOINCREMENT, booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE CASCADE,
  amount_cents INTEGER NOT NULL, method TEXT NOT NULL, status TEXT NOT NULL, reference TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS favorites (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, property_id INTEGER NOT NULL REFERENCES properties(id) ON DELETE CASCADE,
  PRIMARY KEY (user_id, property_id));
CREATE TABLE IF NOT EXISTS reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT, booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE CASCADE,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, property_id INTEGER NOT NULL REFERENCES properties(id) ON DELETE CASCADE,
  rating INTEGER NOT NULL, comment TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notifications (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, kind TEXT NOT NULL,
  data TEXT NOT NULL DEFAULT '{}', is_read INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL, body TEXT NOT NULL, property_id INTEGER,
  is_done INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def database(write: bool = False) -> Iterator[sqlite3.Connection]:
    """Ouvre une transaction. `write=True` prend le verrou tout de suite : deux clients ne peuvent pas réserver les mêmes dates."""
    con = sqlite3.connect(config.DATABASE_PATH, timeout=15, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("BEGIN IMMEDIATE" if write else "BEGIN")
    try:
        yield con
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def initialize() -> None:
    config.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DATABASE_PATH, timeout=15)
    con.execute("PRAGMA journal_mode=WAL")      # lectures et écritures simultanées (FastAPI + Django)
    con.executescript(SCHEMA)
    con.close()
    with database(write=True) as con:
        if con.execute("SELECT COUNT(*) FROM properties").fetchone()[0]:
            return
        for home in json.loads((Path(__file__).parent / "seed.json").read_text("utf-8")):
            photos = [f"/homes/{home['tour']}/{n}.webp" for n in home.pop("shots")]
            home |= {"slug": home["tour"], "photos": json.dumps(photos), "created_at": now(),
                     "description": json.dumps(home["description"], ensure_ascii=False), "amenities": json.dumps(home["amenities"])}
            con.execute(f"INSERT INTO properties({','.join(home)}) VALUES({','.join('?' * len(home))})", tuple(home.values()))


def notify(con: sqlite3.Connection, user_id: int, kind: str, **data) -> None:
    con.execute("INSERT INTO notifications(user_id,kind,data,created_at) VALUES(?,?,?,?)", (user_id, kind, json.dumps(data), now()))
