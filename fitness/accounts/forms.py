from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.validators import RegexValidator

User = get_user_model()

phone_validator = RegexValidator(
    regex=r"^\+?[0-9]{6,20}$",
    message="Phone must contain only digits and optional leading +"
)

class EmailUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email",)

    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))


class EmailAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

class ProfileForm(forms.ModelForm):
    phone = forms.CharField(required=False, validators=[phone_validator])

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "phone",
            "country",
            "city",
            "address_line",
            "postal_code",
        ]
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Last name"}),
            "country": forms.TextInput(attrs={"placeholder": "Country"}),
            "city": forms.TextInput(attrs={"placeholder": "City"}),
            "address_line": forms.TextInput(attrs={"placeholder": "Address"}),
            "postal_code": forms.TextInput(attrs={"placeholder": "Postal code"}),
        }

        phone = forms.CharField(
        required=False,
        validators=[phone_validator],
        widget=forms.TextInput(attrs={
            "inputmode": "tel",
            "pattern": r"\+?[0-9]{6,20}",
            "placeholder": "+380XXXXXXXXX",
        }),
    )

    class Meta:
        model = User
        fields = [
            "first_name", "last_name",
            "phone",
            "country", "city", "address_line", "postal_code",
        ]