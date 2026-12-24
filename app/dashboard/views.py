from datetime import timedelta
from decimal import Decimal

from django.shortcuts import render
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from subscriptions.models import Subscription
from payments.models import Payment


def dashboard(request):
    today = timezone.localdate()
    next_30_days = today + timedelta(days=30)

    # Suscripciones activas
    active_subscriptions = Subscription.objects.filter(
        status=Subscription.Status.ACTIVE,
        currency="COP",
    ).select_related("category")

    active_count = active_subscriptions.count()

    # Gasto mensual y anual estimado
    monthly_estimated = sum(
        (subscription.monthly_equivalent for subscription in active_subscriptions),
        Decimal("0.00"),
    )

    annual_estimated = monthly_estimated * Decimal("12")

    # Inicio del mes actual
    month_start = today.replace(day=1)

    # Pagos realizados durante el mes actual
    paid_this_month = Payment.objects.filter(
        status=Payment.Status.PAID,
        currency="COP",
        payment_date__gte=month_start,
        payment_date__lte=today,
    )

    actual_spending = (
        paid_this_month.aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )

    # Pagos pendientes
    pending_payments = Payment.objects.filter(
        status=Payment.Status.PENDING,
        currency="COP",
    )

    pending_total = (
        pending_payments.aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )

    pending_count = pending_payments.count()

    # Próximas renovaciones
    upcoming_renewals = list(
        Subscription.objects.filter(
            status=Subscription.Status.ACTIVE,
            currency="COP",
            next_billing_date__gte=today,
            next_billing_date__lte=next_30_days,
        )
        .select_related("category")
        .order_by("next_billing_date")
    )

    # Últimos seis meses, incluyendo el actual
    month_starts = []

    for offset in range(5, -1, -1):
        month_number = today.month - offset
        year = today.year

        while month_number <= 0:
            month_number += 12
            year -= 1

        month_starts.append(today.replace(
            year=year,
            month=month_number,
            day=1,
        ))

    chart_start = month_starts[0]

    monthly_payments = (
        Payment.objects.filter(
            status=Payment.Status.PAID,
            currency="COP",
            payment_date__gte=chart_start,
            payment_date__lte=today,
        )
        .annotate(month=TruncMonth("payment_date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    monthly_totals = {
        item["month"]: item["total"]
        for item in monthly_payments
    }

    month_labels = [
        month.strftime("%b %Y")
        for month in month_starts
    ]

    month_values = [
        float(monthly_totals.get(month, Decimal("0.00")))
        for month in month_starts
    ]

    # Gastos por categoría durante el mes actual
    category_expenses = (
        paid_this_month
        .values("subscription__category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    category_labels = [
        item["subscription__category__name"]
        for item in category_expenses
    ]

    category_values = [
        float(item["total"])
        for item in category_expenses
    ]

    context = {
        "active_count": active_count,
        "monthly_estimated": monthly_estimated,
        "annual_estimated": annual_estimated,
        "actual_spending": actual_spending,
        "pending_total": pending_total,
        "pending_count": pending_count,
        "upcoming_renewals": upcoming_renewals,
        "month_labels": month_labels,
        "month_values": month_values,
        "category_labels": category_labels,
        "category_values": category_values,
    }

    return render(request, "dashboard/index.html", context)
