from django.contrib import admin
from .models import Subscription, PriceHistory


class PriceHistoryInline(admin.TabularInline):
    model = PriceHistory
    extra = 0


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "amount",
        "billing_interval",
        "status",
        "next_billing_date",
    )

    list_filter = ("status", "billing_interval", "category")
    search_fields = ("name", "provider")
    inlines = [PriceHistoryInline]


admin.site.register(PriceHistory)
