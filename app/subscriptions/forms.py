from django import forms
from .models import Subscription


class SubscriptionForm(forms.ModelForm):
    class Meta:
        model = Subscription

        fields = [
            "name",
            "provider",
            "category",
            "amount",
            "currency",
            "billing_interval",
            "status",
            "start_date",
            "next_billing_date",
            "end_date",
            "notes",
        ]

        widgets = {
            "start_date": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "next_billing_date": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "end_date": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "notes": forms.Textarea(
                attrs={"rows": 3, "class": "form-control"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            if field.widget.__class__.__name__ not in (
                "DateInput",
                "Textarea",
            ):
                field.widget.attrs["class"] = "form-select" if isinstance(
                    field.widget, forms.Select
                ) else "form-control"
