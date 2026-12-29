from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.views.decorators.http import require_POST

from .models import Payment
from .forms import PaymentForm

import csv
from io import BytesIO

from django.http import HttpResponse
from django.utils.dateparse import parse_date

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

import calendar
from datetime import date
from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from openpyxl.utils import get_column_letter

from subscriptions.models import Subscription, PriceHistory


def payment_list(request):
    payments = get_filtered_payments(request)

    return render(
        request,
        "payments/list.html",
        {
            "payments": payments,
            "query": request.GET.get("q", "").strip(),
            "selected_status": request.GET.get("status", "").strip(),
            "date_from": request.GET.get("date_from", ""),
            "date_to": request.GET.get("date_to", ""),
            "status_choices": Payment.Status.choices,
        },
    )


def payment_detail(request, pk):
    payment = get_object_or_404(
        Payment.objects.select_related("subscription"),
        pk=pk,
    )

    return render(
        request,
        "payments/detail.html",
        {"payment": payment},
    )


def payment_create(request):
    if request.method == "POST":
        form = PaymentForm(request.POST)

        if form.is_valid():
            payment = form.save()
            messages.success(request, "Pago registrado correctamente.")
            return redirect("payments:detail", pk=payment.pk)
    else:
        form = PaymentForm()

    return render(
        request,
        "payments/form.html",
        {"form": form, "page_title": "Registrar pago"},
    )


def payment_update(request, pk):
    payment = get_object_or_404(Payment, pk=pk)

    if request.method == "POST":
        form = PaymentForm(request.POST, instance=payment)

        if form.is_valid():
            form.save()
            messages.success(request, "Pago actualizado correctamente.")
            return redirect("payments:detail", pk=payment.pk)
    else:
        form = PaymentForm(instance=payment)

    return render(
        request,
        "payments/form.html",
        {
            "form": form,
            "page_title": "Editar pago",
            "payment": payment,
        },
    )


@require_POST
def payment_delete(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    payment.delete()

    messages.success(request, "Pago eliminado correctamente.")
    return redirect("payments:list")


def get_filtered_payments(request):
    payments = Payment.objects.select_related(
        "subscription",
        "subscription__category",
    )

    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    date_from = parse_date(request.GET.get("date_from", ""))
    date_to = parse_date(request.GET.get("date_to", ""))

    if query:
        payments = payments.filter(
            Q(subscription__name__icontains=query)
            | Q(subscription__provider__icontains=query)
            | Q(notes__icontains=query)
        )

    if status in Payment.Status.values:
        payments = payments.filter(status=status)

    if date_from:
        payments = payments.filter(payment_date__gte=date_from)

    if date_to:
        payments = payments.filter(payment_date__lte=date_to)

    return payments.order_by("-payment_date", "-id")


def export_payments_csv(request):
    payments = get_filtered_payments(request)

    response = HttpResponse(
        content_type="text/csv; charset=utf-8-sig"
    )
    response["Content-Disposition"] = (
        'attachment; filename="subscription_manager_pagos.csv"'
    )

    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")

    writer.writerow([
        "Suscripción",
        "Proveedor",
        "Categoría",
        "Valor",
        "Moneda",
        "Fecha del pago",
        "Inicio del periodo",
        "Fin del periodo",
        "Estado",
        "Notas",
    ])

    for payment in payments:
        writer.writerow([
            payment.subscription.name,
            payment.subscription.provider,
            payment.subscription.category.name,
            payment.amount,
            payment.currency,
            payment.payment_date,
            payment.period_start or "",
            payment.period_end or "",
            payment.get_status_display(),
            payment.notes,
        ])

    return response


def export_payments_excel(request):
    payments = get_filtered_payments(request)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Pagos"

    headers = [
        "Suscripción",
        "Proveedor",
        "Categoría",
        "Valor",
        "Moneda",
        "Fecha del pago",
        "Inicio del periodo",
        "Fin del periodo",
        "Estado",
        "Notas",
    ]

    sheet.append(headers)

    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="334155",
        )
        cell.alignment = Alignment(horizontal="center")

    for payment in payments:
        sheet.append([
            payment.subscription.name,
            payment.subscription.provider,
            payment.subscription.category.name,
            float(payment.amount),
            payment.currency,
            payment.payment_date,
            payment.period_start,
            payment.period_end,
            payment.get_status_display(),
            payment.notes,
        ])

    # Formato de fechas y valores
    for row in sheet.iter_rows(min_row=2):
        row[3].number_format = '#,##0.00'
        for cell in row[5:8]:
            cell.number_format = "dd/mm/yyyy"

    # Ajustar el ancho de las columnas
    widths = [25, 25, 20, 16, 12, 18, 18, 18, 16, 40]

    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[
            sheet.cell(row=1, column=index).column_letter
        ].width = width

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    )

    response["Content-Disposition"] = (
        'attachment; filename="subscription_manager_pagos.xlsx"'
    )

    return response


def export_financial_report(request):
    today = timezone.localdate()
    month_names = [
        "",
        "Enero", "Febrero", "Marzo", "Abril",
        "Mayo", "Junio", "Julio", "Agosto",
        "Septiembre", "Octubre", "Noviembre", "Diciembre",
    ]

    # Leer y validar los filtros
    period = request.GET.get("period", "month")
    if period not in ["month", "quarter", "year"]:
        period = "month"

    try:
        year = int(request.GET.get("year", today.year))
        if not 2000 <= year <= 2100:
            year = today.year
    except (TypeError, ValueError):
        year = today.year

    try:
        month = int(request.GET.get("month", today.month))
        if not 1 <= month <= 12:
            month = today.month
    except (TypeError, ValueError):
        month = today.month

    try:
        quarter = int(request.GET.get("quarter", 1))
        if not 1 <= quarter <= 4:
            quarter = 1
    except (TypeError, ValueError):
        quarter = 1

    # Calcular el periodo del informe
    if period == "month":
        start_date = date(year, month, 1)
        end_date = date(
            year,
            month,
            calendar.monthrange(year, month)[1],
        )
        period_name = f"{month_names[month]} {year}"

    elif period == "quarter":
        first_month = (quarter - 1) * 3 + 1
        last_month = first_month + 2

        start_date = date(year, first_month, 1)
        end_date = date(
            year,
            last_month,
            calendar.monthrange(year, last_month)[1],
        )
        period_name = f"Trimestre {quarter} de {year}"

    else:
        start_date = date(year, 1, 1)
        end_date = date(year, 12, 31)
        period_name = f"Año {year}"

    # Evitar incluir fechas futuras en el informe
    effective_end = min(end_date, today)

    paid_payments = Payment.objects.filter(
        status=Payment.Status.PAID,
        currency="COP",
        payment_date__gte=start_date,
        payment_date__lte=effective_end,
    )

    actual_spending = (
        paid_payments.aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )

    pending_payments = Payment.objects.filter(
        status=Payment.Status.PENDING,
        currency="COP",
    ).select_related("subscription", "subscription__category")

    pending_total = (
        pending_payments.aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )

    active_subscriptions = Subscription.objects.filter(
        status=Subscription.Status.ACTIVE,
        currency="COP",
    ).select_related("category").order_by("name")

    monthly_estimated = sum(
        (
            subscription.monthly_equivalent
            for subscription in active_subscriptions
        ),
        Decimal("0.00"),
    )

    # Crear el libro
    workbook = Workbook()

    def prepare_sheet(sheet, headers):
        sheet.append(headers)

        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(
                fill_type="solid",
                fgColor="334155",
            )
            cell.alignment = Alignment(horizontal="center")

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

    def finish_sheet(sheet, widths):
        for index, width in enumerate(widths, start=1):
            sheet.column_dimensions[
                get_column_letter(index)
            ].width = width

    # Hoja 1: resumen
    summary = workbook.active
    summary.title = "Resumen"

    summary.append(["INFORME FINANCIERO"])
    summary["A1"].font = Font(bold=True, size=16)

    summary.append(["Periodo", period_name])
    summary.append(["Fecha de generación", today])
    summary.append(["Suscripciones activas", active_subscriptions.count()])
    summary.append(["Gasto mensual estimado", monthly_estimated])
    summary.append(["Gasto anual estimado", monthly_estimated * 12])
    summary.append(["Gasto real del periodo", actual_spending])
    summary.append(["Pagos pendientes", pending_payments.count()])
    summary.append(["Valor pendiente", pending_total])

    summary["A3"].font = Font(bold=True)
    for row in range(4, 10):
        summary.cell(row=row, column=1).font = Font(bold=True)

    for row in [7, 8, 9]:
        summary.cell(row=row, column=2).number_format = '#,##0.00'

    summary["B5"].number_format = '#,##0.00'
    summary["B6"].number_format = '#,##0.00'
    summary.column_dimensions["A"].width = 32
    summary.column_dimensions["B"].width = 28

    # Hoja 2: gastos mensuales del año seleccionado
    monthly_sheet = workbook.create_sheet("Gastos mensuales")

    prepare_sheet(monthly_sheet, ["Mes", "Gasto real (COP)"])

    monthly_data = (
        Payment.objects.filter(
            status=Payment.Status.PAID,
            currency="COP",
            payment_date__year=year,
            payment_date__lte=today,
        )
        .annotate(month=TruncMonth("payment_date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    monthly_totals = {
        item["month"].month: item["total"]
        for item in monthly_data
    }

    for month_number in range(1, 13):
        monthly_sheet.append([
            month_names[month_number],
            monthly_totals.get(month_number, Decimal("0.00")),
        ])

    for row in range(2, 14):
        monthly_sheet.cell(row=row, column=2).number_format = '#,##0.00'

    finish_sheet(monthly_sheet, [22, 24])

    # Hoja 3: gastos por categoría del periodo seleccionado
    category_sheet = workbook.create_sheet("Por categoría")

    prepare_sheet(
        category_sheet,
        ["Categoría", "Gasto real (COP)"],
    )

    category_data = (
        paid_payments
        .values("subscription__category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    for item in category_data:
        category_sheet.append([
            item["subscription__category__name"] or "Sin categoría",
            item["total"],
        ])

    for row in range(2, category_sheet.max_row + 1):
        category_sheet.cell(row=row, column=2).number_format = '#,##0.00'

    finish_sheet(category_sheet, [30, 24])

    # Hoja 4: suscripciones activas
    subscription_sheet = workbook.create_sheet("Suscripciones")

    prepare_sheet(
        subscription_sheet,
        [
            "Suscripción",
            "Proveedor",
            "Categoría",
            "Valor",
            "Moneda",
            "Frecuencia",
            "Equivalente mensual",
            "Próximo cobro",
        ],
    )

    for subscription in active_subscriptions:
        subscription_sheet.append([
            subscription.name,
            subscription.provider,
            subscription.category.name,
            subscription.amount,
            subscription.currency,
            subscription.get_billing_interval_display(),
            subscription.monthly_equivalent,
            subscription.next_billing_date,
        ])

    for row in range(2, subscription_sheet.max_row + 1):
        for column in [4, 7]:
            subscription_sheet.cell(
                row=row,
                column=column,
            ).number_format = '#,##0.00'

        subscription_sheet.cell(
            row=row,
            column=8,
        ).number_format = "dd/mm/yyyy"

    finish_sheet(
        subscription_sheet,
        [25, 25, 20, 16, 12, 18, 24, 18],
    )

    # Hoja 5: pagos pendientes
    pending_sheet = workbook.create_sheet("Pagos pendientes")

    prepare_sheet(
        pending_sheet,
        [
            "Suscripción",
            "Proveedor",
            "Categoría",
            "Valor",
            "Moneda",
            "Fecha del pago",
            "Notas",
        ],
    )

    for payment in pending_payments.order_by("payment_date"):
        pending_sheet.append([
            payment.subscription.name,
            payment.subscription.provider,
            payment.subscription.category.name,
            payment.amount,
            payment.currency,
            payment.payment_date,
            payment.notes,
        ])

    for row in range(2, pending_sheet.max_row + 1):
        pending_sheet.cell(row=row, column=4).number_format = '#,##0.00'
        pending_sheet.cell(row=row, column=6).number_format = "dd/mm/yyyy"

    finish_sheet(
        pending_sheet,
        [25, 25, 20, 16, 12, 18, 40],
    )

    # Hoja 6: historial de precios
    history_sheet = workbook.create_sheet("Historial de precios")

    prepare_sheet(
        history_sheet,
        [
            "Suscripción",
            "Valor",
            "Moneda",
            "Frecuencia",
            "Fecha efectiva",
        ],
    )

    price_history = PriceHistory.objects.select_related(
        "subscription"
    ).order_by("-effective_from", "-created_at")

    for history in price_history:
        history_sheet.append([
            history.subscription.name,
            history.amount,
            history.currency,
            history.get_billing_interval_display(),
            history.effective_from,
        ])

    for row in range(2, history_sheet.max_row + 1):
        history_sheet.cell(row=row, column=2).number_format = '#,##0.00'
        history_sheet.cell(row=row, column=5).number_format = "dd/mm/yyyy"

    finish_sheet(history_sheet, [25, 16, 12, 18, 18])

    # Preparar descarga
    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    )

    response["Content-Disposition"] = (
        'attachment; filename="subscription_manager_informe.xlsx"'
    )

    return response
