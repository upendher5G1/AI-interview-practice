from django.conf import settings
from django.db import models
from django.db.models import Q
import uuid

from questions.models import Difficulty, InterviewType, JobCategory, JobRole, Question
from resumes.models import Resume


class ExperienceLevel(models.TextChoices):
    FRESHER = "fresher", "Fresher"
    ZERO_TO_ONE = "0-1", "0-1 year"
    ONE_TO_TWO = "1-2", "1-2 years"


class InterviewProgram(models.Model):
    """A complete five-round assessment owned by one candidate."""

    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="interview_programs",
    )
    resume = models.ForeignKey(
        Resume, on_delete=models.PROTECT, related_name="interview_programs",
    )
    job_category = models.CharField(max_length=10, choices=JobCategory.choices)
    selected_roles = models.JSONField(default=list)
    experience_level = models.CharField(max_length=10, choices=ExperienceLevel.choices)
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices, default=Difficulty.MEDIUM)
    passing_score = models.PositiveSmallIntegerField(default=70)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                check=Q(passing_score__gte=1) & Q(passing_score__lte=100),
                name="interview_program_passing_score_1_100",
            ),
        ]

    def __str__(self):
        return f"InterviewProgram<{self.user_id}:{self.pk}>"

    @property
    def current_round(self):
        return self.round_attempts.filter(
            status__in=[InterviewRoundAttempt.Status.AVAILABLE, InterviewRoundAttempt.Status.IN_PROGRESS]
        ).order_by("round_number", "attempt_number").first()


class InterviewRoundAttempt(models.Model):
    """One attempt at a round; failed attempts remain in history for unlimited retries."""

    class RoundType(models.TextChoices):
        RESUME = "resume", "Resume Round"
        TECHNICAL = "technical", "Technical Round"
        CODING = "coding", "Coding Round"
        HR = "hr", "HR Round"
        MANAGER = "manager", "Manager Round"

    class Status(models.TextChoices):
        LOCKED = "locked", "Locked"
        AVAILABLE = "available", "Available"
        IN_PROGRESS = "in_progress", "In Progress"
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"

    program = models.ForeignKey(
        InterviewProgram, on_delete=models.CASCADE, related_name="round_attempts",
    )
    round_number = models.PositiveSmallIntegerField()
    round_type = models.CharField(max_length=20, choices=RoundType.choices)
    attempt_number = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.LOCKED)
    question_count = models.PositiveSmallIntegerField(default=0)
    score = models.FloatField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["round_number", "attempt_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["program", "round_number", "attempt_number"],
                name="unique_interview_round_attempt",
            ),
            models.CheckConstraint(
                check=Q(round_number__gte=1) & Q(round_number__lte=5),
                name="interview_round_number_1_5",
            ),
            models.CheckConstraint(
                check=Q(score__isnull=True) | (Q(score__gte=0) & Q(score__lte=100)),
                name="interview_round_score_0_100",
            ),
        ]

    def __str__(self):
        return f"{self.program_id}: {self.get_round_type_display()} #{self.attempt_number}"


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


class RoundQuestion(models.Model):
    """A generated question belonging to one specific round attempt."""
    attempt = models.ForeignKey(
        InterviewRoundAttempt, on_delete=models.CASCADE, related_name="questions"
    )
    order = models.PositiveSmallIntegerField()
    text = models.TextField()
    competency = models.CharField(max_length=100, blank=True)
    expected_answer = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(fields=["attempt", "order"], name="unique_round_question_order"),
        ]

    def __str__(self):
        return f"Round {self.attempt.round_number} Q{self.order}: {self.text[:60]}"


class RoundAnswer(models.Model):
    """Candidate response and AI/heuristic feedback for a generated question."""
    question = models.OneToOneField(
        RoundQuestion, on_delete=models.CASCADE, related_name="answer"
    )
    answer_text = models.TextField()
    score = models.FloatField(default=0, help_text="Score on a 0-10 scale")
    communication_score = models.FloatField(default=0)
    technical_score = models.FloatField(default=0)
    confidence_score = models.FloatField(default=0)
    structure_score = models.FloatField(default=0)
    what_was_good = models.JSONField(default=list, blank=True)
    what_was_wrong = models.JSONField(default=list, blank=True)
    what_was_missing = models.JSONField(default=list, blank=True)
    improved_answer = models.TextField(blank=True)
    follow_up_question = models.TextField(blank=True)
    used_ai = models.BooleanField(default=False)
    raw_ai_response = models.JSONField(default=dict, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Answer<{self.question_id}: {self.score}/10>"
