from django.conf import settings
from django.db import models


class ProblemCategory(models.TextChoices):
    BEGINNER = "beginner", "Beginner"
    INTERMEDIATE = "intermediate", "Intermediate"
    ADVANCED = "advanced", "Advanced"


class CodingProblem(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    category = models.CharField(max_length=20, choices=ProblemCategory.choices)
    difficulty = models.CharField(max_length=10, default="easy")

    statement = models.TextField()
    example_input = models.TextField(blank=True)
    example_output = models.TextField(blank=True)
    explanation = models.TextField(blank=True)

    # Each test case: {"input": "...", "expected_output": "..."}
    # The candidate's code must define a function `solve(input_str)` that
    # returns a string, OR read from stdin and print to stdout — the runner
    # supports stdin/stdout style since that's what freshers are used to.
    test_cases = models.JSONField(default=list)

    starter_code = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category", "title"]

    def __str__(self):
        return self.title


class CodingSubmission(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="coding_submissions"
    )
    problem = models.ForeignKey(CodingProblem, on_delete=models.CASCADE, related_name="submissions")
    code = models.TextField()
    language = models.CharField(max_length=20, default="python")

    passed = models.BooleanField(default=False)
    result = models.JSONField(default=dict, blank=True)  # per-test-case pass/fail + output
    error = models.TextField(blank=True)

    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"Submission<{self.user}: {self.problem.title} - {'PASS' if self.passed else 'FAIL'}>"
