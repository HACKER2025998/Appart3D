"""Parcours complets de l'API. Lancer : docker compose run --rm api python -m unittest discover -s tests"""
import os
import tempfile
import unittest
from datetime import date, timedelta

os.environ.update(DATABASE_PATH=tempfile.mkdtemp() + "/t.sqlite3", SMTP_HOST="", ADMIN_EMAILS="boss@example.com", APP_ENV="development")
from fastapi.testclient import TestClient  # noqa: E402
from app import config, db  # noqa: E402
from app.main import app  # noqa: E402

config.RESEND_SECONDS = 0
D = lambda n: (date.today() + timedelta(days=n)).isoformat()


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = TestClient(app)
        cls.c = cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)

    def call(self, verb, path, token=None, status=200, **body):
        r = self.c.request(verb, "/api" + path, json=body or None, headers={"Authorization": f"Bearer {token}"} if token else {})
        self.assertEqual(r.status_code, status, f"{verb} {path}: {r.text}")
        return r.json()

    def account(self, email):
        ch = self.call("POST", "/auth/register", name="Test User", email=email, password="secret123")
        return self.call("POST", "/auth/verify", challenge=ch["challenge"], code=ch["dev_code"])["token"]

    def test_login_always_needs_password_and_code(self):
        self.account("a@example.com")
        self.assertEqual(self.call("POST", "/auth/login", status=401, email="a@example.com", password="nope")["detail"], "bad_credentials")
        ch = self.call("POST", "/auth/login", email="a@example.com", password="secret123")
        self.assertNotIn("token", ch)
        wrong = f"{(int(ch['dev_code']) + 1) % 10**6:06d}"
        for _ in range(5):
            self.assertEqual(self.call("POST", "/auth/verify", status=400, challenge=ch["challenge"], code=wrong)["detail"], "code_wrong")
        self.assertEqual(self.call("POST", "/auth/verify", status=400, challenge=ch["challenge"], code=ch["dev_code"])["detail"], "code_locked")
        ch = self.call("POST", "/auth/login", email="a@example.com", password="secret123")
        token = self.call("POST", "/auth/verify", challenge=ch["challenge"], code=ch["dev_code"])["token"]
        self.call("POST", "/auth/verify", status=400, challenge=ch["challenge"], code=ch["dev_code"])     # usage unique
        self.assertEqual(self.call("GET", "/auth/me", token)["email"], "a@example.com")
        self.call("POST", "/auth/logout", token)
        self.call("GET", "/auth/me", token, 401)

    def test_register_rules_and_lockout(self):
        self.account("b@example.com")
        self.call("POST", "/auth/register", status=409, name="Bob", email="B@example.com", password="secret123")
        self.call("POST", "/auth/register", status=422, name="Bob", email="weak@example.com", password="short")
        for _ in range(8):
            self.call("POST", "/auth/login", status=401, email="b@example.com", password="x")
        self.call("POST", "/auth/login", status=429, email="b@example.com", password="secret123")

    def test_reset_password_closes_sessions(self):
        token = self.account("c@example.com")
        ch = self.call("POST", "/auth/forgot", email="c@example.com")
        self.call("POST", "/auth/verify", status=400, challenge=ch["challenge"], code=ch["dev_code"])     # un code de reset n'ouvre pas de session
        self.call("POST", "/auth/reset", challenge=ch["challenge"], code=ch["dev_code"], password="another456")
        self.call("GET", "/auth/me", token, 401)
        self.call("POST", "/auth/login", email="c@example.com", password="another456")
        self.assertNotIn("dev_code", self.call("POST", "/auth/forgot", email="ghost@example.com"))

    def test_booking_flow(self):
        a, b = self.account("d@example.com"), self.account("e@example.com")
        stay = dict(property_id=1, start=D(10), end=D(13), guests=2)
        booking = self.call("POST", "/bookings", a, 201, **stay)
        self.assertEqual((booking["nights"], booking["subtotal_cents"], booking["fee_cents"]), (3, 20400, 1632))
        self.call("POST", "/bookings", b, 409, **stay)
        self.call("GET", f"/bookings/{booking['id']}", b, 404)
        self.call("POST", f"/bookings/{booking['id']}/pay", b, 404, method="card")
        self.assertEqual(self.call("POST", f"/bookings/{booking['id']}/pay", a, method="mobile_money")["status"], "confirmed")
        self.call("POST", f"/bookings/{booking['id']}/pay", a, 409, method="card")
        self.assertNotIn(1, [h["id"] for h in self.call("GET", f"/homes?start={D(12)}&end={D(15)}")])
        self.call("POST", "/bookings", b, 201, **stay | {"start": D(13), "end": D(14)})                  # départ = arrivée suivante
        self.call("POST", f"/bookings/{booking['id']}/review", a, 409, rating=5)
        self.assertEqual(self.call("GET", "/notifications", a)[0]["kind"], "booking_confirmed")
        self.assertEqual(self.call("POST", f"/bookings/{booking['id']}/cancel", a)["status"], "cancelled")
        self.call("POST", "/bookings", b, 422, **stay | {"guests": 9})
        self.call("POST", "/bookings", b, 422, **stay | {"start": D(-1)})
        q = self.call("GET", f"/homes/sika-loft/quote?start={D(40)}&end={D(70)}")
        self.assertEqual((q["rate"], q["subtotal_cents"]), ("month", 115000))

    def test_review_after_stay(self):
        a = self.account("f@example.com")
        booking = self.call("POST", "/bookings", a, 201, property_id=2, start=D(1), end=D(3), guests=2)
        self.call("POST", f"/bookings/{booking['id']}/pay", a, method="card")
        with db.database(write=True) as con:
            con.execute("UPDATE bookings SET start_date=?,end_date=? WHERE id=?", (D(-5), D(-2), booking["id"]))
        self.call("POST", f"/bookings/{booking['id']}/review", a, 201, rating=4, comment="Lovely pool")
        self.call("POST", f"/bookings/{booking['id']}/review", a, 409, rating=1)
        self.assertEqual(self.call("GET", "/homes/maison-baobab")["rating"], 4)

    def test_admin(self):
        user, boss = self.account("g@example.com"), self.account("boss@example.com")
        for path in ("stats", "homes", "users", "bookings", "messages"):
            self.call("GET", f"/admin/{path}", user, 403)
            self.call("GET", f"/admin/{path}", status=401)
            self.call("GET", f"/admin/{path}", boss)
        home = {k: v for k, v in self.call("GET", "/homes/3").items() if k not in ("id", "slug", "created_at", "rating", "review_count", "busy", "reviews")}
        new = self.call("POST", "/admin/homes", boss, 201, **home | {"name": "Test Home"})
        hid = self.call("GET", f"/homes/{new['slug']}")["id"]
        self.call("POST", "/admin/homes", boss, 422, **home | {"photos": ["https://evil.example/x.png"]})
        self.call("PUT", f"/admin/homes/{hid}", boss, **home | {"price_night": 77})
        self.call("POST", f"/admin/homes/{hid}/blocks", boss, 201, start=D(5), end=D(9), reason="paint")
        self.call("POST", "/bookings", user, 409, property_id=hid, start=D(6), end=D(7), guests=1)
        self.call("DELETE", f"/admin/homes/{hid}", boss)
        r = self.c.post("/api/admin/photos", content=b"<svg onload=alert(1)>", headers={"Authorization": f"Bearer {boss}"})
        self.assertEqual(r.status_code, 415)
        uid = self.call("GET", "/auth/me", user)["id"]
        self.call("PATCH", f"/admin/users/{uid}", boss, is_active=False)
        self.call("GET", "/auth/me", user, 401)
        self.call("POST", "/auth/login", status=403, email="g@example.com", password="secret123")
        self.assertIn("ticket=", self.call("POST", "/admin/ticket", boss)["url"])

    def test_first_account_is_admin_when_no_address_is_listed(self):
        saved, config.ADMIN_EMAILS = config.ADMIN_EMAILS, set()
        try:
            with db.database(write=True) as con:        # poste neuf : aucun compte
                con.execute("DELETE FROM users")
            first, second = self.account("first@example.com"), self.account("second@example.com")
            self.call("GET", "/admin/stats", first)
            self.call("GET", "/admin/stats", second, 403)
        finally:
            config.ADMIN_EMAILS = saved


if __name__ == "__main__":
    unittest.main()
