from django.conf import settings
from django.db import models


class Project(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="projects"
    )
    name = models.CharField(max_length=200)
    description = models.TextField()
    technologies = models.CharField(
        max_length=500, help_text="Comma-separated, e.g. Django, PostgreSQL, REST API"
    )
    features = models.TextField(blank=True)
    role = models.CharField(max_length=255, blank=True)
    challenges = models.TextField(blank=True)
    database = models.CharField(max_length=100, blank=True)
    apis = models.CharField(max_length=255, blank=True)
    github_url = models.URLField(blank=True)
    deployment_url = models.URLField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def technologies_list(self):
        return [t.strip() for t in self.technologies.split(",") if t.strip()]


class ProjectQuestion(models.Model):
    """AI-generated interview questions specific to a user's project."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="generated_questions")
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.text[:80]
