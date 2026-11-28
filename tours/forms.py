from django import forms
from django.contrib.auth.models import User
from django.utils.html import strip_tags
from .models import Review, TourDateSlot


class ReviewForm(forms.ModelForm):
    """
    Server-side validation form for submitting a traveler review.
    Includes XSS sanitization (strip_tags) and rating validation (1-5 stars).
    """

    class Meta:
        model = Review
        fields = ["author_name", "country", "rating", "title", "comment", "travel_month"]

    def clean_title(self):
        title = strip_tags(self.cleaned_data.get("title", "")).strip()
        if len(title) < 3:
            raise forms.ValidationError("Review title must be at least 3 characters long.")
        return title

    def clean_comment(self):
        comment = strip_tags(self.cleaned_data.get("comment", "")).strip()
        if len(comment) < 10:
            raise forms.ValidationError("Please share at least 10 characters about your experience.")
        return comment


class BookingForm(forms.Form):
    """
    Validates tour reservation input (chosen date slot, number of guests, currency,
    and traveler contact info). Also checks seat availability in PostgreSQL.
    """
    CURRENCY_CHOICES = [
        ("EUR", "EUR (€)"),
        ("NOK", "NOK (kr)"),
        ("USD", "USD ($)"),
    ]

    date_slot = forms.ModelChoiceField(
        queryset=TourDateSlot.objects.all().order_by("start_date"),
        empty_label=None,
        error_messages={"required": "Please select a departure date."},
    )
    guests_count = forms.IntegerField(
        min_value=1,
        max_value=12,
        initial=2,
        error_messages={
            "min_value": "At least 1 guest is required.",
            "max_value": "Maximum group booking online is 12 guests.",
        },
    )
    currency = forms.ChoiceField(choices=CURRENCY_CHOICES, initial="EUR")
    full_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=False)
    phone = forms.CharField(max_length=40, required=False)
    special_requests = forms.CharField(widget=forms.Textarea, required=False)

    def clean_full_name(self):
        return strip_tags(self.cleaned_data.get("full_name", "")).strip()

    def clean_phone(self):
        return strip_tags(self.cleaned_data.get("phone", "")).strip()

    def clean_special_requests(self):
        return strip_tags(self.cleaned_data.get("special_requests", "")).strip()

    def clean(self):
        cleaned_data = super().clean()
        date_slot = cleaned_data.get("date_slot")
        guests_count = cleaned_data.get("guests_count")

        if date_slot and guests_count:
            if guests_count > date_slot.available_seats:
                raise forms.ValidationError(
                    f"Only {date_slot.available_seats} seat(s) left for {date_slot.date_range_display}. "
                    f"Please choose fewer guests or another departure date."
                )
        return cleaned_data


class TravelerRegistrationForm(forms.Form):
    """
    Handles new traveler registration with password matching and uniqueness validation.
    """
    username = forms.CharField(max_length=50)
    full_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=40, required=False)
    password = forms.CharField(widget=forms.PasswordInput, min_length=6)
    password_confirm = forms.CharField(widget=forms.PasswordInput, min_length=6)

    def clean_username(self):
        username = strip_tags(self.cleaned_data.get("username", "")).strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already taken. Please choose another or sign in.")
        return username

    def clean_full_name(self):
        return strip_tags(self.cleaned_data.get("full_name", "")).strip()

    def clean(self):
        cleaned_data = super().clean()
        pw = cleaned_data.get("password")
        pw2 = cleaned_data.get("password_confirm")
        if pw and pw2 and pw != pw2:
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data
