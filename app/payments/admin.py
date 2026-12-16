from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "subscription",
        "amount",
        "payment_date",
        "status",
    )

    list_filter = ("status", "payment_date")
    search_fields = ("subscription__name",)
