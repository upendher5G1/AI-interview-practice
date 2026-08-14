from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse


class User(AbstractUser):
    """Custom user model so we can extend it later without a painful migration."""
    email = models.EmailField(unique=True)

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return self.username


class ExperienceLevel(models.TextChoices):
    FRESHER = "fresher", "Fresher"
    ZERO_TO_ONE = "0-1", "0-1 year"
    ONE_TO_TWO = "1-2", "1-2 years"
    TWO_PLUS = "2+", "2+ years"


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")

    full_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=150, blank=True)

    education = models.CharField(max_length=255, blank=True)
    degree = models.CharField(max_length=150, blank=True)
    college = models.CharField(max_length=255, blank=True)
    graduation_year = models.PositiveIntegerField(null=True, blank=True)

    experience_level = models.CharField(
        max_length=20, choices=ExperienceLevel.choices, default=ExperienceLevel.FRESHER
    )
    target_job_role = models.CharField(max_length=150, blank=True)
    skills = models.TextField(
        blank=True, help_text="Comma-separated list of skills, e.g. Python, Django, SQL"
    )

    github_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile<{self.user.username}>"

    def get_absolute_url(self):
        return reverse("accounts:profile")

    @property
    def skills_list(self):
        return [s.strip() for s in self.skills.split(",") if s.strip()]
