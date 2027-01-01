import re
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

INPUT_ATTRS = {"class": "form-input"}


class SignUpForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={**INPUT_ATTRS, "type": "email",
                                       "autocomplete": "email",
                                       "placeholder": "you@example.com"}),
        help_text="We use this for order updates.",
    )

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {**INPUT_ATTRS, "autocomplete": "username", "minlength": "3",
             "pattern": "[A-Za-z0-9_.-]+",
             "placeholder": "e.g. zohaib.naseer"})
        self.fields["username"].help_text = "3+ characters: letters, numbers, . _ - only."
        for name in ("password1", "password2"):
            self.fields[name].widget.attrs.update(
                {**INPUT_ATTRS, "autocomplete": "new-password", "minlength": "8"})
        self.fields["password1"].help_text = (
            "At least 8 characters, not all numbers and not a common password.")
        self.fields["password2"].help_text = "Type the same password again."

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if len(username) < 3:
            raise forms.ValidationError("Username must be at least 3 characters.")
        if not re.fullmatch(r"[A-Za-z0-9_.\-]+", username):
            raise forms.ValidationError(
                "Username can only contain letters, numbers and . _ - characters.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                "This username is already taken. Please choose another one.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists. Please login instead.")
        return email


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {**INPUT_ATTRS, "autocomplete": "username", "required": True,
             "placeholder": "Your username"})
        self.fields["password"].widget.attrs.update(
            {**INPUT_ATTRS, "autocomplete": "current-password", "required": True,
             "placeholder": "Your password"})
        self.error_messages["invalid_login"] = (
            "Username or password is incorrect. Please check and try again.")


class CheckoutForm(forms.Form):
    full_name = forms.CharField(
        max_length=120, min_length=3, label="Full name",
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "autocomplete": "name",
                                      "minlength": "3", "required": True,
                                      "placeholder": "e.g. Zohaib Bin Naseer"}),
        error_messages={"min_length": "Please enter your full name (at least 3 characters).",
                        "required": "Full name is required."})
    phone = forms.CharField(
        max_length=20, label="Mobile number",
        help_text="Pakistani mobile e.g. 0300-1234567 or +92 300 1234567",
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "type": "tel", "inputmode": "tel",
                                      "autocomplete": "tel", "required": True,
                                      "pattern": r"(\+92|0)3[0-9 \-]{9,11}",
                                      "placeholder": "0300-1234567"}),
        error_messages={"required": "Mobile number is required."})
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={**INPUT_ATTRS, "type": "email",
                                       "autocomplete": "email",
                                       "placeholder": "you@example.com (optional)"}),
        error_messages={"invalid": "Enter a valid email address, e.g. you@example.com."})
    address = forms.CharField(
        min_length=10, label="Complete address",
        widget=forms.Textarea(attrs={**INPUT_ATTRS, "rows": 3, "minlength": "10",
                                     "required": True, "autocomplete": "street-address",
                                     "placeholder": "House no, street, area / block"}),
        error_messages={"min_length": "Please enter your complete address (house, street and area).",
                        "required": "Complete address is required."})
    city = forms.CharField(
        max_length=80, min_length=2,
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "autocomplete": "address-level2",
                                      "minlength": "2", "required": True,
                                      "placeholder": "e.g. Lahore"}),
        error_messages={"min_length": "Please enter your city name.",
                        "required": "City is required."})
    payment_method = forms.ChoiceField(
        choices=[("Cash on Delivery", "Cash on Delivery")],
        widget=forms.RadioSelect, initial="Cash on Delivery")

    def clean_phone(self):
        phone = re.sub(r"[\s\-()]", "", self.cleaned_data["phone"].strip())
        if phone.startswith("0092"):
            phone = "+92" + phone[4:]
        if not re.fullmatch(r"(\+92|0)3\d{9}", phone):
            raise forms.ValidationError(
                "Enter a valid Pakistani mobile number, e.g. 0300-1234567.")
        local = "0" + phone[3:] if phone.startswith("+92") else phone
        return f"{local[:4]}-{local[4:]}"

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 3 or not re.search(r"[A-Za-z]", name):
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_address(self):
        address = " ".join(self.cleaned_data["address"].split())
        if len(address) < 10:
            raise forms.ValidationError(
                "Please enter your complete address (house, street and area).")
        return address

    def clean_city(self):
        city = " ".join(self.cleaned_data["city"].split())
        if len(city) < 2 or not re.fullmatch(r"[A-Za-z .'\-]+", city):
            raise forms.ValidationError("Please enter a valid city name, e.g. Lahore.")
        return city.title()


class ReviewForm(forms.Form):
    rating = forms.TypedChoiceField(
        choices=[(5, "★★★★★ Excellent"), (4, "★★★★ Very good"), (3, "★★★ Average"),
                 (2, "★★ Poor"), (1, "★ Very poor")],
        coerce=int, widget=forms.RadioSelect, label="Your rating",
        error_messages={"required": "Please choose a star rating."})
    title = forms.CharField(
        max_length=120, min_length=3, label="Review title",
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "minlength": "3", "required": True,
                                      "placeholder": "e.g. Great quality, fast delivery"}),
        error_messages={"min_length": "Please write a short review title.",
                        "required": "Review title is required."})
    body = forms.CharField(
        min_length=10, label="Your review",
        widget=forms.Textarea(attrs={**INPUT_ATTRS, "rows": 4, "minlength": "10",
                                     "required": True,
                                     "placeholder": "What did you like? How was the quality and delivery?"}),
        error_messages={"min_length": "Please write a little more (at least 10 characters).",
                        "required": "Review is required."})


class CouponForm(forms.Form):
    code = forms.CharField(
        max_length=40, label="Coupon code",
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "required": True,
                                      "placeholder": "e.g. WELCOME10",
                                      "style": "text-transform:uppercase"}),
        error_messages={"required": "Please enter a coupon code."})


class TrackOrderForm(forms.Form):
    order_number = forms.CharField(
        max_length=20, label="Order number",
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "required": True,
                                      "placeholder": "e.g. TB-1A2B3C4D",
                                      "style": "text-transform:uppercase"}),
        error_messages={"required": "Order number is required."})
    phone = forms.CharField(
        max_length=20, label="Mobile number used for the order",
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "type": "tel", "inputmode": "tel",
                                      "required": True, "placeholder": "0300-1234567"}),
        error_messages={"required": "Mobile number is required."})

    def clean_order_number(self):
        return self.cleaned_data["order_number"].strip().upper()

    def clean_phone(self):
        phone = re.sub(r"[\s\-()]", "", self.cleaned_data["phone"].strip())
        if phone.startswith("0092"):
            phone = "+92" + phone[4:]
        if not re.fullmatch(r"(\+92|0)3\d{9}", phone):
            raise forms.ValidationError(
                "Enter a valid Pakistani mobile number, e.g. 0300-1234567.")
        local = "0" + phone[3:] if phone.startswith("+92") else phone
        return f"{local[:4]}-{local[4:]}"


class ContactForm(forms.Form):
    name = forms.CharField(
        max_length=120, min_length=3, label="Your name",
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "autocomplete": "name",
                                      "minlength": "3", "required": True}),
        error_messages={"min_length": "Please enter your name.",
                        "required": "Name is required."})
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={**INPUT_ATTRS, "type": "email",
                                       "autocomplete": "email", "required": True}),
        error_messages={"invalid": "Enter a valid email address, e.g. you@example.com.",
                        "required": "Email is required."})
    subject = forms.CharField(
        max_length=160, min_length=3,
        widget=forms.TextInput(attrs={**INPUT_ATTRS, "minlength": "3", "required": True,
                                      "placeholder": "What is this about?"}),
        error_messages={"min_length": "Please enter a subject.",
                        "required": "Subject is required."})
    message = forms.CharField(
        min_length=10,
        widget=forms.Textarea(attrs={**INPUT_ATTRS, "rows": 5, "minlength": "10",
                                     "required": True,
                                     "placeholder": "Write your message here..."}),
        error_messages={"min_length": "Please write a little more (at least 10 characters).",
                        "required": "Message is required."})


class NewsletterForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"type": "email", "required": True,
                                       "placeholder": "Your email for sale alerts",
                                       "aria-label": "Email address for newsletter"}),
        error_messages={"invalid": "Enter a valid email address, e.g. you@example.com.",
                        "required": "Email is required."})

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()
