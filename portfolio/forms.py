import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import (
    AccountProfile,
    BlockedPeriod,
    BusinessProfile,
    ContactInquiry,
    Product,
    Review,
    Service,
    ServiceCategory,
    WorkingHours,
)


User = get_user_model()


class RegistrationForm(UserCreationForm):
    email = forms.EmailField()
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150, required=False)
    phone = forms.CharField(max_length=24)
    role = forms.ChoiceField(choices=AccountProfile.Role.choices)
    business_name = forms.CharField(max_length=160, required=False)
    business_type = forms.ChoiceField(choices=BusinessProfile.BusinessType.choices, required=False)

    class Meta:
        model = User
        fields = (
            "username", "email", "first_name", "last_name", "phone", "role",
            "business_name", "business_type", "password1", "password2",
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account already uses this email.")
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("role") == AccountProfile.Role.PROFESSIONAL and not cleaned.get("business_name"):
            self.add_error("business_name", "Enter your business or professional name.")
        return cleaned


class BusinessProfileForm(forms.ModelForm):
    class Meta:
        model = BusinessProfile
        fields = (
            "name", "business_type", "description", "phone", "whatsapp_number",
            "address", "county", "town", "image_url", "logo",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = (
            "category", "name", "description", "price", "price_min", "price_max",
            "pricing_type", "duration_minutes",
            "is_price_configured", "is_duration_configured", "is_available",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "pricing_type": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = ServiceCategory.objects.filter(is_active=True)
        self.fields["price_min"].required = False
        self.fields["price_max"].required = False
        self.fields["pricing_type"].required = False
        self.fields["price_min"].help_text = "Starting price in Kenyan Shillings (KSh)."
        self.fields["price_max"].help_text = "Maximum price in KSh (leave blank for fixed or starting-from prices)."
        self.fields["price"].help_text = "Fixed price in KSh (used when pricing type is Fixed)."

    def clean(self):
        cleaned = super().clean()
        pricing_type = cleaned.get("pricing_type") or Service.PricingType.FIXED
        cleaned["pricing_type"] = pricing_type
        price = cleaned.get("price") or 0
        if cleaned.get("price_min") in (None, ""):
            cleaned["price_min"] = price
        if pricing_type != Service.PricingType.PRICE_RANGE:
            cleaned["price_max"] = None
        return cleaned


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ("category", "name", "description", "price", "stock_quantity", "image", "image_url", "is_active")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = ServiceCategory.objects.filter(is_active=True)


class WorkingHoursForm(forms.ModelForm):
    class Meta:
        model = WorkingHours
        fields = ("weekday", "is_open", "opens_at", "closes_at", "break_starts_at", "break_ends_at")
        widgets = {
            "opens_at": forms.TimeInput(attrs={"type": "time"}),
            "closes_at": forms.TimeInput(attrs={"type": "time"}),
            "break_starts_at": forms.TimeInput(attrs={"type": "time"}),
            "break_ends_at": forms.TimeInput(attrs={"type": "time"}),
        }


class BlockedPeriodForm(forms.ModelForm):
    class Meta:
        model = BlockedPeriod
        fields = ("date", "is_all_day", "starts_at", "ends_at", "reason")
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "starts_at": forms.TimeInput(attrs={"type": "time"}),
            "ends_at": forms.TimeInput(attrs={"type": "time"}),
        }


class CheckoutForm(forms.Form):
    phone = forms.CharField(max_length=24)
    delivery_address = forms.CharField(max_length=240, widget=forms.Textarea(attrs={"rows": 3}))

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not re.fullmatch(r"[+\d][\d\s().-]{6,22}", phone):
            raise forms.ValidationError("Enter a valid contact phone number.")
        return phone

    def clean_delivery_address(self):
        address = self.cleaned_data["delivery_address"].strip()
        if not address:
            raise forms.ValidationError("Enter a delivery address.")
        return address


class ContactInquiryForm(forms.ModelForm):
    class Meta:
        model = ContactInquiry
        fields = ("name", "email", "subject", "message")
        widgets = {"message": forms.Textarea(attrs={"rows": 5})}


class ReviewForm(forms.ModelForm):
    appointment_reference = forms.CharField(max_length=11)

    class Meta:
        model = Review
        fields = ("appointment_reference", "rating", "quote")
        widgets = {"quote": forms.Textarea(attrs={"rows": 4})}
