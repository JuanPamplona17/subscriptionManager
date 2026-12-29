import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.shortcuts import render
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from subscriptions.models import Subscription
from payments.models import Payment


def dashboard(request):
    today = timezone.localdate()
    month_names = [
        "",
        "Enero", "Febrero", "Marzo", "Abril",
        "Mayo", "Junio", "Julio", "Agosto",
        "Septiembre", "Octubre", "Noviembre", "Diciembre",
    ]
    next_30_days = today + timedelta(days=30)

    # Parámetros del filtro
    selected_period = request.GET.get("period", "month")
    selected_year = request.GET.get("year", str(today.year))
    selected_month = request.GET.get("month", str(today.month))
    selected_quarter = request.GET.get(
        "quarter", str((today.month - 1) // 3 + 1))

    if selected_period not in ["month", "quarter", "year"]:
        selected_period = "month"

    try:
        selected_year = int(selected_year)
        if not 2000 <= selected_year <= 2100:
            selected_year = today.year
    except (TypeError, ValueError):
        selected_year = today.year

    try:
        selected_month = int(selected_month)
        if not 1 <= selected_month <= 12:
            selected_month = today.month
    except (TypeError, ValueError):
        selected_month = today.month

    try:
        selected_quarter = int(selected_quarter)
        if not 1 <= selected_quarter <= 4:
            selected_quarter = 1
    except (TypeError, ValueError):
        selected_quarter = 1

    # Calcular el rango de fechas seleccionado
    if selected_period == "month":
        period_start = date(selected_year, selected_month, 1)
        last_day = calendar.monthrange(selected_year, selected_month)[1]
        period_end = date(selected_year, selected_month, last_day)
        period_label = f"{month_names[selected_month]} {selected_year}"

    elif selected_period == "quarter":
        first_month = (selected_quarter - 1) * 3 + 1
        period_start = date(selected_year, first_month, 1)
        last_month = first_month + 2
        last_day = calendar.monthrange(selected_year, last_month)[1]
        period_end = date(selected_year, last_month, last_day)
        period_label = f"Trimestre {selected_quarter} de {selected_year}"

    else:
        period_start = date(selected_year, 1, 1)
        period_end = date(selected_year, 12, 31)
        period_label = f"Año {selected_year}"

    # Suscripciones activas
    active_subscriptions = Subscription.objects.filter(
        status=Subscription.Status.ACTIVE,
        currency="COP",
    ).select_related("category")

    active_count = active_subscriptions.count()

    monthly_estimated = sum(
        (
            subscription.monthly_equivalent
            for subscription in active_subscriptions
        ),
        Decimal("0.00"),
    )

    annual_estimated = monthly_estimated * Decimal("12")

    # Pagos realizados dentro del periodo seleccionado
    paid_this_period = Payment.objects.filter(
        status=Payment.Status.PAID,
        currency="COP",
        payment_date__gte=period_start,
        payment_date__lte=period_end,
    )

    actual_spending = (
        paid_this_period.aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )

    # Pagos pendientes, independientemente del periodo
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
    upcoming_renewals = Subscription.objects.filter(
        status=Subscription.Status.ACTIVE,
        currency="COP",
        next_billing_date__gte=today,
        next_billing_date__lte=next_30_days,
    ).select_related("category").order_by("next_billing_date")

    # Gastos de los últimos seis meses
    month_starts = []

    for offset in range(5, -1, -1):
        month_number = today.month - offset
        year = today.year

        while month_number <= 0:
            month_number += 12
            year -= 1

        month_starts.append(
            today.replace(year=year, month=month_number, day=1)
        )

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

    month_short_names = [
        "",
        "Ene", "Feb", "Mar", "Abr",
        "May", "Jun", "Jul", "Ago",
        "Sep", "Oct", "Nov", "Dic",
    ]

    month_labels = [
        f"{month_short_names[month.month]} {month.year}"
        for month in month_starts
    ]

    month_values = [
        float(monthly_totals.get(month, Decimal("0.00")))
        for month in month_starts
    ]

    # Gastos por categoría dentro del periodo seleccionado
    category_expenses = (
        paid_this_period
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
        "selected_period": selected_period,
        "selected_year": selected_year,
        "selected_month": selected_month,
        "selected_quarter": selected_quarter,
        "period_label": period_label,
        "years": range(max(2000, today.year - 5), today.year + 2),
        "months": [
            (number, month_names[number])
            for number in range(1, 13)
        ],
        "quarters": [
            (1, "Primer trimestre"),
            (2, "Segundo trimestre"),
            (3, "Tercer trimestre"),
            (4, "Cuarto trimestre"),
        ],
    }

    return render(request, "dashboard/index.html", context)
