from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.views.decorators.http import require_POST

from .models import Payment
from .forms import PaymentForm


def payment_list(request):
    payments = Payment.objects.select_related(
        "subscription",
        "subscription__category",
    )

    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    if query:
        payments = payments.filter(
            Q(subscription__name__icontains=query)
            | Q(subscription__provider__icontains=query)
            | Q(notes__icontains=query)
        )

    if status in Payment.Status.values:
        payments = payments.filter(status=status)

    return render(
        request,
        "payments/list.html",
        {
            "payments": payments,
            "query": query,
            "selected_status": status,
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
