from django import forms
from .models import Order

from django.core.validators import RegexValidator

card_number_validator = RegexValidator(r"^\d{16}$", "Card number must be 16 digits.")
card_exp_validator = RegexValidator(r"^(0[1-9]|1[0-2])\/\d{2}$", "Use MM/YY format.")
card_cvc_validator = RegexValidator(r"^\d{3,4}$", "CVC must be 3–4 digits.")

class CheckoutForm(forms.Form):
    DELIVERY_CHOICES = [
        ("nova_poshta", "Nova Poshta"),
        ("pickup", "Self pickup"),
        ("ukrposhta", "Ukrposhta"),
    ]

    PAYMENT_CHOICES = [
        ("cod", "Cash on delivery"),
        ("card", "Card"),
    ]

    full_name = forms.CharField(max_length=120)
    phone = forms.CharField(max_length=30)
    email = forms.EmailField()

    country = forms.CharField(max_length=80, required=False)
    city = forms.CharField(max_length=80, required=False)
    address_line = forms.CharField(max_length=255, required=False)
    postal_code = forms.CharField(max_length=20, required=False)

    delivery_method = forms.ChoiceField(choices=DELIVERY_CHOICES, widget=forms.RadioSelect)
    payment_method = forms.ChoiceField(choices=PAYMENT_CHOICES, widget=forms.RadioSelect)

    # card fields (optional by default; become required if payment_method=card)
    card_number = forms.CharField(required=False, validators=[card_number_validator])
    card_exp = forms.CharField(required=False, validators=[card_exp_validator])
    card_cvc = forms.CharField(required=False, validators=[card_cvc_validator])

    notes = forms.CharField(required=False, widget=forms.Textarea)

    def clean(self):
        cleaned = super().clean()

        pm = cleaned.get("payment_method")
        dm = cleaned.get("delivery_method")

        # card required if card payment
        if pm == "card":
            for f in ("card_number", "card_exp", "card_cvc"):
                if not cleaned.get(f):
                    self.add_error(f, "This field is required for card payments.")

        # delivery rules
        if dm in ("nova_poshta", "ukrposhta"):
            for f in ("city", "address_line"):
                if not cleaned.get(f):
                    self.add_error(f, "Required for selected delivery method.")

            # postal code only for Ukrposhta (обычно нужен индекс)
            if dm == "ukrposhta" and not cleaned.get("postal_code"):
                self.add_error("postal_code", "Postal code is required for Ukrposhta.")

        # pickup: address optional
        return cleaned
