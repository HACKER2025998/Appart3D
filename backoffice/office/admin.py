"""Écrans du back-office. Réservations et paiements se consultent ici ; ils se modifient dans le tableau de bord du site,
qui vérifie les dates et prévient le client."""
from django.contrib import admin

from .models import Booking, Client, Home, Message, Payment, Review

admin.site.site_header = admin.site.site_title = "Appart3D back office"
admin.site.index_title = "Records"


class ReadOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Home)
class HomeAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "city", "price_night", "price_month", "is_active")
    list_filter = ("type", "city", "is_active")
    search_fields = ("name", "city", "address")
    list_editable = ("price_night", "price_month", "is_active")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "email_verified", "is_active", "last_login")
    list_filter = ("is_active", "email_verified")
    search_fields = ("name", "email")
    readonly_fields = ("email", "email_verified")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Booking)
class BookingAdmin(ReadOnly):
    list_display = ("reference", "home", "client", "start_date", "end_date", "status", "total_cents")
    list_filter = ("status", "home")
    search_fields = ("reference", "client__email")


@admin.register(Payment)
class PaymentAdmin(ReadOnly):
    list_display = ("reference", "booking", "amount_cents", "method", "status", "created_at")


@admin.register(Review)
class ReviewAdmin(ReadOnly):
    list_display = ("home", "client", "rating", "comment")

    def has_delete_permission(self, request, obj=None):
        return True         # modération


@admin.register(Message)
class MessageAdmin(ReadOnly):
    list_display = ("name", "email", "body", "is_done", "created_at")
