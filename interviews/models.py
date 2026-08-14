from django.conf import settings
from django.db import models
import uuid

from questions.models import Difficulty, InterviewType, JobRole, Question


class ExperienceLevel(models.TextChoices):
    FRESHER = "fresher", "Fresher"
    ZERO_TO_ONE = "0-1", "0-1 year"
    ONE_TO_TWO = "1-2", "1-2 years"


class InterviewSession(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        ABANDONED = "abandoned", "Abandoned"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="interview_sessions"
    )
    job_role = models.CharField(max_length=30, choices=JobRole.choices)
    experience_level = models.CharField(max_length=10, choices=ExperienceLevel.choices)
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices)
    interview_type = models.CharField(max_length=20, choices=InterviewType.choices)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    overall_score = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"Session<{self.user}: {self.get_job_role_display()} / {self.get_interview_type_display()}>"

    @property
    def question_count(self):
        return self.interview_questions.count()


class InterviewQuestion(models.Model):
    """A question actually asked within a session — may reference a bank
    Question, or be an AI-generated one-off (question_text used instead)."""
    session = models.ForeignKey(
        InterviewSession, on_delete=models.CASCADE, related_name="interview_questions"
    )
    question = models.ForeignKey(
        Question, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    question_text = models.TextField()
    order = models.PositiveIntegerField(default=0)
    asked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["session", "order"]

    def __str__(self):
        return self.question_text[:80]


class InterviewAnswer(models.Model):
    interview_question = models.OneToOneField(
        InterviewQuestion, on_delete=models.CASCADE, related_name="answer"
    )
    answer_text = models.TextField()

    score = models.FloatField(null=True, blank=True)
    communication_score = models.FloatField(null=True, blank=True)
    technical_score = models.FloatField(null=True, blank=True)
    confidence_score = models.FloatField(null=True, blank=True)
    structure_score = models.FloatField(null=True, blank=True)

    what_was_good = models.JSONField(default=list, blank=True)
    what_was_wrong = models.JSONField(default=list, blank=True)
    what_was_missing = models.JSONField(default=list, blank=True)
    improved_answer = models.TextField(blank=True)
    follow_up_question = models.TextField(blank=True)

    raw_ai_response = models.JSONField(default=dict, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Answer<{self.interview_question}: {self.score}>"


class Certificate(models.Model):
    """
    A completion certificate for a finished mock interview session.
    Uses a UUID (not the DB pk) as the public verification identifier so
    certificate URLs can't be enumerated.
    """
    session = models.OneToOneField(
        InterviewSession, on_delete=models.CASCADE, related_name="certificate"
    )
    verification_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    # Snapshot fields — captured at issue time so the certificate stays
    # accurate even if the user later changes their profile name.
    candidate_name = models.CharField(max_length=150)
    job_role = models.CharField(max_length=30, choices=JobRole.choices)
    interview_type = models.CharField(max_length=20, choices=InterviewType.choices)
    overall_score = models.FloatField()

    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issued_at"]

    def __str__(self):
        return f"Certificate<{self.candidate_name}: {self.verification_id}>"
