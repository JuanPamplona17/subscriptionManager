from django.shortcuts import render
from django.utils import timezone

from collections import defaultdict
from decimal import Decimal
from datetime import timedelta

from subscriptions.models import Subscription


def index(request):
    today = timezone.localdate()

    # Por ahora el dashboard trabaja en COP.
    active_subscriptions = list(
        Subscription.objects.filter(
            status=Subscription.Status.ACTIVE,
            currency="COP",
        ).select_related("category")
    )

    # Gasto mensual equivalente.
    monthly_total = sum(
        (s.monthly_equivalent for s in active_subscriptions),
        Decimal("0.00"),
    )

    annual_total = monthly_total * Decimal("12")

    # Proximas renovaciones en los proximos 30 días.
    upcoming = Subscription.objects.filter(
        status=Subscription.Status.ACTIVE,
        currency="COP",
        next_billing_date__gte=today,
        next_billing_date__lte=today + timedelta(days=30),
    ).select_related("category").order_by("next_billing_date")

    # Distribución de gastos por categoria.
    category_totals = defaultdict(lambda: Decimal("0.00"))

    for subscription in active_subscriptions:
        category_totals[subscription.category.name] += (
            subscription.monthly_equivalent
        )

    chart_labels = list(category_totals.keys())
    chart_values = [
        float(value) for value in category_totals.values()
    ]

    context = {
        "today": today,
        "active_count": len(active_subscriptions),
        "monthly_total": monthly_total,
        "annual_total": annual_total,
        "upcoming": upcoming,
        "upcoming_count": upcoming.count(),
        "chart_labels": chart_labels,
        "chart_values": chart_values,
    }

    return render(request, "dashboard/index.html", context)
