from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Profile

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = [
            "full_name", "phone", "location",
            "education", "degree", "college", "graduation_year",
            "experience_level", "target_job_role", "skills",
            "github_url", "linkedin_url", "portfolio_url",
        ]
        widgets = {
            "skills": forms.Textarea(attrs={"rows": 3, "placeholder": "Python, Django, SQL, Git"}),
        }
