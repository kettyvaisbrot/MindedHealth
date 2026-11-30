from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import get_user_model

User = get_user_model()

class CustomUserCreationForm(UserCreationForm):
    ROLE_CHOICES = (
        ('patient', 'מטופל'),
        ('therapist', 'מטפל'),
        ('family', 'בני משפחה'),
    )

    role = forms.ChoiceField(choices=ROLE_CHOICES, required=True)
    patient_email = forms.EmailField(
        required=False,
        help_text="נדרש אם מתחברים כמשתמש בן משפחה"
    )

    class Meta:
        model = User
        fields = ("username", "email", "role", "password1", "password2")

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")
        patient_email = cleaned_data.get("patient_email")

        if role == "family" and not patient_email:
            self.add_error("patient_email", "האימייל של המטופל נדרש לבני משפחה")

        return cleaned_data


class CustomAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="שם משתמש או אימייל",
        widget=forms.TextInput(attrs={"autofocus": True})
    )

    class Meta:
        model = User
        fields = ("username", "password")
