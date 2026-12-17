from django.urls import path
from . import views

app_name = "subscriptions"

urlpatterns = [
    path("", views.subscription_list, name="list"),
    path("new/", views.subscription_create, name="create"),
    path("<in:pk>/", views.subscription_detail, name="detail"),
    path("<in:pk>/edit/", views.subscription_update, name="update"),
    path(
        "<in:pk>/status/",
        views.subscription_change_status,
        name="change_status"
    ),
    path(
        "<in:pk>/delete/",
        views.subscription_delete,
        name="delete"
    )
]
