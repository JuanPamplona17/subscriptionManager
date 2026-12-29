from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class Payment(models.Model):
    class Status(models.TextChoices):
        PAID = "paid", "Pagado"
        PENDING = "pending", "Pendiente"
        FAILED = "failed", "Fallido"

    subscription = models.ForeignKey(
        "subscriptions.Subscription",
        on_delete=models.PROTECT,
        related_name="payments",
        verbose_name="Suscripción",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal(0.01))],
        verbose_name="Valor",
    )

    currency = models.CharField(
        max_length=3,
        default="COP",
        verbose_name="Moneda",
    )

    payment_date = models.DateField(verbose_name="Fecha del pago")
    period_start = models.DateField(
        null=True,
        blank=True,
        verbose_name="Inicio del periodo",
    )
    period_end = models.DateField(
        null=True,
        blank=True,
        verbose_name="Fin del periodo",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PAID,
        verbose_name="Estado",
    )

    notes = models.TextField(blank=True, verbose_name="Notas")

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
    )

    class Meta:
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        ordering = ["-payment_date"]

    def __str__(self):
        return (
            f"{self.subscription.name} - "
            f"{self.amount} {self.currency}"
        )
