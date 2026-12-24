from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.views.decorators.http import require_POST

from .models import Subscription, PriceHistory
from .forms import SubscriptionForm

from django.db import transaction
from django.utils import timezone


def subscription_list(request):
    subscriptions = Subscription.objects.select_related(
        "category"
    ).order_by("next_billing_date", "name")

    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    if query:
        subscriptions = subscriptions.filter(
            Q(name__icontains=query)
            | Q(provider__icontains=query)
            | Q(category__name__icontains=query)
        )

    valid_statuses = Subscription.Status.values

    if status in valid_statuses:
        subscriptions = subscriptions.filter(status=status)

    context = {
        "subscriptions": subscriptions,
        "query": query,
        "selected_status": status,
        "status_choices": Subscription.Status.choices,
    }

    return render(
        request,
        "subscriptions/list.html",
        context,
    )


def subscription_detail(request, pk):
    subscription = get_object_or_404(
        Subscription.objects.select_related("category"),
        pk=pk,
    )

    payments = subscription.payments.all()[:10]
    price_history = subscription.price_history.all()

    return render(
        request,
        "subscriptions/detail.html",
        {
            "subscription": subscription,
            "payments": payments,
            "price_history": price_history,
            "status_choices": Subscription.Status.choices,
        },
    )


def subscription_create(request):
    if request.method == "POST":
        form = SubscriptionForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                subscription = form.save()

                PriceHistory.objects.create(
                    subscription=subscription,
                    amount=subscription.amount,
                    currency=subscription.currency,
                    billing_interval=subscription.billing_interval,
                    effective_from=subscription.start_date,
                )

            messages.success(request, "Suscripción creada correctamente.")
            return redirect("subscriptions:detail", pk=subscription.pk)
    else:
        form = SubscriptionForm()

    return render(
        request,
        "subscriptions/form.html",
        {"form": form, "page_title": "Nueva suscripción"},
    )


def subscription_update(request, pk):
    subscription = get_object_or_404(Subscription, pk=pk)

    if request.method == "POST":
        form = SubscriptionForm(request.POST, instance=subscription)

        if form.is_valid():
            old_pricing = (
                subscription.amount,
                subscription.currency,
                subscription.billing_interval,
            )

            with transaction.atomic():
                subscription = form.save()

                new_pricing = (
                    subscription.amount,
                    subscription.currency,
                    subscription.billing_interval,
                )

                if old_pricing != new_pricing:
                    PriceHistory.objects.create(
                        subscription=subscription,
                        amount=subscription.amount,
                        currency=subscription.currency,
                        billing_interval=subscription.billing_interval,
                        effective_from=timezone.localdate(),
                    )

            messages.success(request, "Suscripción actualizada correctamente.")
            return redirect("subscriptions:detail", pk=subscription.pk)
    else:
        form = SubscriptionForm(instance=subscription)

    return render(
        request,
        "subscriptions/form.html",
        {
            "form": form,
            "page_title": "Editar suscripción",
            "subscription": subscription,
        },
    )


@require_POST
def subscription_change_status(request, pk):
    subscription = get_object_or_404(
        Subscription,
        pk=pk,
    )

    new_status = request.POST.get("status")

    valid_statuses = Subscription.Status.values

    if new_status not in valid_statuses:
        messages.error(request, "Estado no válido.")
        return redirect(
            "subscriptions:detail",
            pk=subscription.pk,
        )

    subscription.status = new_status
    subscription.save(update_fields=["status", "updated_at"])

    messages.success(
        request,
        f"Estado actualizado: {subscription.get_status_display()}.",
    )

    return redirect(
        "subscriptions:detail",
        pk=subscription.pk,
    )


@require_POST
def subscription_delete(request, pk):
    subscription = get_object_or_404(
        Subscription,
        pk=pk,
    )

    if subscription.payments.exists():
        messages.error(
            request,
            "No se puede eliminar una suscripción que tiene pagos registrados. "
            "Puedes cancelarla para conservar su historial.",
        )
        return redirect(
            "subscriptions:detail",
            pk=subscription.pk,
        )

    subscription.delete()

    messages.success(
        request,
        "Suscripción eliminada correctamente.",
    )

    return redirect("subscriptions:list")
