from django.conf import settings
from django.db import models


class UserProgress(models.Model):
    """A point-in-time snapshot of a user's category scores, so the
    dashboard can chart progress over time."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="progress_snapshots"
    )
    python_score = models.FloatField(default=0)
    django_score = models.FloatField(default=0)
    sql_score = models.FloatField(default=0)
    coding_score = models.FloatField(default=0)
    hr_score = models.FloatField(default=0)
    communication_score = models.FloatField(default=0)
    overall_score = models.FloatField(default=0)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at"]

    def __str__(self):
        return f"Progress<{self.user}: {self.overall_score} @ {self.recorded_at:%Y-%m-%d}>"


class Recommendation(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommendations"
    )
    text = models.CharField(max_length=255)
    source = models.CharField(
        max_length=50,
        help_text="Where this recommendation came from, e.g. 'resume_analysis', 'job_match'",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.text[:80]
