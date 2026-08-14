from django.conf import settings
from django.db import models

from resumes.models import Resume


class JobDescription(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="job_descriptions"
    )
    title = models.CharField(max_length=255, blank=True)
    raw_text = models.TextField()
    parsed_skills = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title or self.raw_text[:60]


class JobMatch(models.Model):
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name="job_matches")
    job_description = models.ForeignKey(
        JobDescription, on_delete=models.CASCADE, related_name="matches"
    )

    match_percentage = models.PositiveSmallIntegerField(default=0)
    matching_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    important_keywords = models.JSONField(default=list, blank=True)
    recommended_skills_to_learn = models.JSONField(default=list, blank=True)
    resume_improvements = models.JSONField(default=list, blank=True)
    interview_topics = models.JSONField(default=list, blank=True)

    priority_high = models.JSONField(default=list, blank=True)
    priority_medium = models.JSONField(default=list, blank=True)
    priority_low = models.JSONField(default=list, blank=True)

    raw_ai_response = models.JSONField(default=dict, blank=True)
    matched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-matched_at"]

    def __str__(self):
        return f"Match<{self.resume.original_filename} vs {self.job_description}: {self.match_percentage}%>"
