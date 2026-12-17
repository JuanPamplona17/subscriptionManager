from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models import Q

from .models import Subscription
from .forms import SubscriptionForm


def subscription_list(request):
    subscriptions = Subscription.objects.select_related(
        "category"
    ).order_by("next_billing_date", "name")

    query = request.GET.get("q", "").strip()

    if query:
        subscriptions = subscriptions.filter(
            Q(name__icontains=query) |
            Q(provider__icontains=query) |
            Q(category__name__icontains=query)
        )

    return render(
        request,
        "subscriptions/list.html",
        {
            "subscriptions": subscriptions,
            "query": query,
        }
    )


def subscription_create(request):
    if request.method == "POST":
        form = SubscriptionForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Suscripción creada correctamente."
            )
            return redirect("subscriptions:list")
    else:
        form = SubscriptionForm()

    return render(
        request,
        "subscriptions/form.html",
        {"form": form}
    )
