"""Miroir des tables créées par FastAPI (managed=False : Django ne modifie jamais leur schéma)."""
from django.db import models


class Router:
    """Envoie les modèles de `office` vers la base de FastAPI, tout le reste vers celle de Django."""

    def db_for_read(self, model, **_):
        return "stays" if model._meta.app_label == "office" else "default"

    db_for_write = db_for_read

    def allow_relation(self, a, b, **_):
        return self.db_for_read(a) == self.db_for_read(b)

    def allow_migrate(self, db, app_label, **_):
        return db == "default" and app_label != "office"


class Client(models.Model):
    email = models.EmailField(unique=True)
    name = models.TextField()
    phone = models.TextField(blank=True, default="")
    email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)
    language = models.TextField(default="en")
    currency = models.TextField(default="USD")
    created_at = models.TextField(editable=False)
    last_login = models.TextField(null=True, editable=False)

    class Meta:
        managed, db_table = False, "users"

    def __str__(self):
        return f"{self.name} <{self.email}>"


class Home(models.Model):
    slug = models.SlugField(unique=True)
    name = models.TextField()
    type = models.CharField(max_length=20, choices=[(t, t) for t in ("apartment", "loft", "villa")])
    city = models.CharField(max_length=80)
    country = models.CharField(max_length=80)
    address = models.CharField(max_length=160, blank=True, default="")
    latitude, longitude = models.FloatField(), models.FloatField()
    price_night, price_month = models.PositiveIntegerField(), models.PositiveIntegerField()
    area, beds, baths, guests = (models.PositiveIntegerField() for _ in range(4))
    tag = models.CharField(max_length=30, blank=True, default="")
    description = models.JSONField(default=dict)
    amenities, photos = models.JSONField(default=list), models.JSONField(default=list)
    tour = models.CharField(max_length=60, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.TextField(editable=False)

    class Meta:
        managed, db_table = False, "properties"

    def __str__(self):
        return self.name


class Booking(models.Model):
    reference = models.TextField(editable=False)
    client = models.ForeignKey(Client, models.DO_NOTHING, db_column="user_id")
    home = models.ForeignKey(Home, models.DO_NOTHING, db_column="property_id")
    start_date, end_date = models.DateField(), models.DateField()
    guests, nights = models.PositiveIntegerField(), models.PositiveIntegerField()
    total_cents = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=[(s, s) for s in ("pending", "confirmed", "cancelled")])
    note = models.TextField(blank=True, default="")
    created_at = models.TextField(editable=False)

    class Meta:
        managed, db_table = False, "bookings"

    def __str__(self):
        return self.reference


class Payment(models.Model):
    booking = models.OneToOneField(Booking, models.DO_NOTHING)
    amount_cents = models.PositiveIntegerField()
    method, status, reference, created_at = (models.TextField() for _ in range(4))

    class Meta:
        managed, db_table = False, "payments"


class Review(models.Model):
    booking = models.OneToOneField(Booking, models.DO_NOTHING)
    client = models.ForeignKey(Client, models.DO_NOTHING, db_column="user_id")
    home = models.ForeignKey(Home, models.DO_NOTHING, db_column="property_id")
    rating = models.PositiveIntegerField()
    comment, created_at = models.TextField(blank=True), models.TextField()

    class Meta:
        managed, db_table = False, "reviews"


class Message(models.Model):
    name, email, body = models.TextField(), models.EmailField(), models.TextField()
    is_done = models.BooleanField(default=False)
    created_at = models.TextField(editable=False)

    class Meta:
        managed, db_table = False, "messages"
