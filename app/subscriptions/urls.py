from django.urls import path
from . import views

app_name = "subscriptions"

urlpatters = [
    path("", views.subscriptions_list, name="list"),
    path("new/", views.subscriptions_create, name="create"),
]
