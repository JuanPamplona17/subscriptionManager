from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("", views.payment_list, name="list"),
    path("new/", views.payment_create, name="create"),
    path("<int:pk>/", views.payment_detail, name="detail"),
    path("<int:pk>/edit/", views.payment_update, name="update"),
    path("<int:pk>/delete/", views.payment_delete, name="delete"),
    path("export/csv/", views.export_payments_csv, name="export_csv"),
    path("export/excel/", views.export_payments_excel, name="export_excel"),
]
