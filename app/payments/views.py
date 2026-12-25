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
