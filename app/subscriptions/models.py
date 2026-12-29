from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class Subscription(models.Model):
    class BillingInterval(models.TextChoices):
        WEEKLY = "weekly", "Semanal"
        MONTHLY = "monthly", "Mensual"
        QUARTERLY = "quarterly", "Trimestral"
        SEMIANNUAL = "semiannual", "Semestral"
        YEARLY = "yearly", "Anual"

    class Status(models.TextChoices):
        ACTIVE = "active", "Activa"
        TRIAL = "trial", "Prueba gratuita"
        PAUSED = "paused", "Pausada"
        CANCELED = "canceled", "Cancelada"

    name = models.CharField(max_length=150, verbose_name="Nombre")

    provider = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Proveedor",
    )

    category = models.ForeignKey(
        "categories.Category",
        on_delete=models.PROTECT,
        related_name="subscriptions",
        verbose_name="Categoría",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor",
    )

    currency = models.CharField(
        max_length=3,
        default="COP",
        verbose_name="Moneda",
    )

    billing_interval = models.CharField(
        max_length=20,
        choices=BillingInterval.choices,
        default=BillingInterval.MONTHLY,
        verbose_name="Frecuencia de cobro",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name="Estado",
    )

    start_date = models.DateField(verbose_name="Fecha de inicio")
    next_billing_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Próximo cobro",
    )

    end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Fecha de finalización",
    )

    notes = models.TextField(blank=True, verbose_name="Notas")

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Última actualización",
    )

    class Meta:
        verbose_name = "Suscripción"
        verbose_name_plural = "Suscripciones"
        ordering = ["next_billing_date", "name"]

    def __str__(self):
        return self.name

    @property
    def monthly_equivalent(self):
        multipliers = {
            self.BillingInterval.WEEKLY: Decimal("52") / Decimal("12"),
            self.BillingInterval.MONTHLY: Decimal("1"),
            self.BillingInterval.QUARTERLY: Decimal("1") / Decimal("3"),
            self.BillingInterval.SEMIANNUAL: Decimal("1") / Decimal("6"),
            self.BillingInterval.YEARLY: Decimal("1") / Decimal("12"),
        }

        return (
            self.amount * multipliers[self.billing_interval]
        ).quantize(Decimal("0.01"))

    @property
    def annual_equivalent(self):
        return (
            self.monthly_equivalent * Decimal("12")
        ).quantize(Decimal("0.01"))


class PriceHistory(models.Model):
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name="price_history",
        verbose_name="Suscripción",
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor",
    )
    currency = models.CharField(
        max_length=3,
        default="COP",
        verbose_name="Moneda",
    )
    billing_interval = models.CharField(
        max_length=20,
        choices=Subscription.BillingInterval.choices,
        default=Subscription.BillingInterval.MONTHLY,
        verbose_name="Frecuencia de cobro",
    )
    effective_from = models.DateField(verbose_name="Fecha efectiva")
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
    )

    class Meta:
        verbose_name = "Historial de precio"
        verbose_name_plural = "Historial de precios"
        ordering = ["-effective_from", "-created_at"]

    def __str__(self):
        return (
            f"{self.subscription.name}: "
            f"{self.amount} {self.currency} desde {self.effective_from}"
        )
