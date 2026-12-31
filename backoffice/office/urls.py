"""Entrée par ticket : le mot de passe et l'OTP sont vérifiés par le site, jamais ici."""
import hashlib
from datetime import datetime, timezone

from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model, login
from django.db import connections, transaction
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import path


def enter(request):
    """Échange un ticket à usage unique (créé par POST /api/admin/ticket) contre une session Django d'une heure."""
    h = hashlib.sha256(request.GET.get("ticket", "").encode()).hexdigest()
    with transaction.atomic(using="stays"), connections["stays"].cursor() as cur:
        cur.execute("DELETE FROM tickets WHERE token_hash=%s RETURNING user_id, expires_at", [h])
        ticket = cur.fetchone()
        if ticket and ticket[1] > datetime.now(timezone.utc).isoformat():
            cur.execute("SELECT email FROM users WHERE id=%s AND is_active=1", [ticket[0]])
            row = cur.fetchone()
        else:
            row = None
    if row is None:
        return HttpResponse("This link has expired. Open the back office again from the Appart3D dashboard.", status=403, content_type="text/plain")
    user, created = get_user_model().objects.get_or_create(username=row[0], defaults={"email": row[0], "is_staff": True, "is_superuser": True})
    if created:
        user.set_unusable_password()
        user.save()
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("/admin/")


urlpatterns = [
    path("", lambda r: redirect("/admin/")),
    path("enter/", enter),
    path("admin/login/", lambda r: redirect(settings.SITE_URL + "/admin")),
    path("admin/", admin.site.urls),
]
