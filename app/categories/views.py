from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CategoryForm
from .models import Category


def category_list(request):
    categories = Category.objects.annotate(
        subscription_count=Count("subscriptions")
    ).order_by("name")

    query = request.GET.get("q", "").strip()

    if query:
        categories = categories.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    return render(
        request,
        "categories/list.html",
        {
            "categories": categories,
            "query": query,
        },
    )


def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Categoría creada correctamente.")
            return redirect("categories:list")
    else:
        form = CategoryForm()

    return render(
        request,
        "categories/form.html",
        {
            "form": form,
            "page_title": "Nueva categoría",
        },
    )


def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)

    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)

        if form.is_valid():
            form.save()
            messages.success(request, "Categoría actualizada correctamente.")
            return redirect("categories:list")
    else:
        form = CategoryForm(instance=category)

    return render(
        request,
        "categories/form.html",
        {
            "form": form,
            "page_title": "Editar categoría",
            "category": category,
        },
    )


@require_POST
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)

    if category.subscriptions.exists():
        messages.error(
            request,
            "No se puede eliminar una categoría que tiene suscripciones "
            "asociadas.",
        )
        return redirect("categories:list")

    category.delete()
    messages.success(request, "Categoría eliminada correctamente.")
    return redirect("categories:list")
