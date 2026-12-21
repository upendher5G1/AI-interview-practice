from django.db import models


class Difficulty(models.TextChoices):
    EASY = "easy", "Easy"
    MEDIUM = "medium", "Medium"
    HARD = "hard", "Hard"


class InterviewType(models.TextChoices):
    HR = "hr", "HR"
    TECHNICAL = "technical", "Technical"
    CODING = "coding", "Coding"
    SQL = "sql", "SQL"
    PROJECT = "project", "Project"
    BEHAVIORAL = "behavioral", "Behavioral"
    MIXED = "mixed", "Mixed"


class JobCategory(models.TextChoices):
    IT = "it", "IT"
    NON_IT = "non_it", "Non-IT"


class JobRole(models.TextChoices):
    # IT roles
    PYTHON_DEVELOPER = "python_developer", "Python Developer"
    DJANGO_DEVELOPER = "django_developer", "Django Developer"
    BACKEND_DEVELOPER = "backend_developer", "Backend Developer"
    FULL_STACK_DEVELOPER = "full_stack_developer", "Full Stack Developer"
    SOFTWARE_DEVELOPER = "software_developer", "Software Developer"
    JAVA_DEVELOPER = "java_developer", "Java Developer"
    DATA_ANALYST = "data_analyst", "Data Analyst"
    FRONTEND_DEVELOPER = "frontend_developer", "Frontend Developer"
    DEVOPS_ENGINEER = "devops_engineer", "DevOps Engineer"
    QA_ENGINEER = "qa_engineer", "QA Engineer"
    DATA_SCIENTIST = "data_scientist", "Data Scientist"
    # Non-IT roles
    HR_EXECUTIVE = "hr_executive", "HR Executive"
    SALES_EXECUTIVE = "sales_executive", "Sales Executive"
    MARKETING_EXECUTIVE = "marketing_executive", "Marketing Executive"
    CUSTOMER_SUPPORT = "customer_support", "Customer Support"
    BUSINESS_ANALYST = "business_analyst", "Business Analyst"
    FINANCE_EXECUTIVE = "finance_executive", "Finance Executive"
    OPERATIONS_EXECUTIVE = "operations_executive", "Operations Executive"


IT_JOB_ROLES = {
    JobRole.PYTHON_DEVELOPER, JobRole.DJANGO_DEVELOPER,
    JobRole.BACKEND_DEVELOPER, JobRole.FULL_STACK_DEVELOPER,
    JobRole.SOFTWARE_DEVELOPER, JobRole.JAVA_DEVELOPER,
    JobRole.DATA_ANALYST, JobRole.FRONTEND_DEVELOPER,
    JobRole.DEVOPS_ENGINEER, JobRole.QA_ENGINEER,
    JobRole.DATA_SCIENTIST,
}
NON_IT_JOB_ROLES = {
    JobRole.HR_EXECUTIVE, JobRole.SALES_EXECUTIVE,
    JobRole.MARKETING_EXECUTIVE, JobRole.CUSTOMER_SUPPORT,
    JobRole.BUSINESS_ANALYST, JobRole.FINANCE_EXECUTIVE,
    JobRole.OPERATIONS_EXECUTIVE,
}


class Category(models.Model):
    """Top-level grouping, e.g. Python, Django, SQL, HR, Behavioral."""
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Topic(models.Model):
    """Sub-grouping within a category, e.g. OOP, Decorators, Joins."""
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="topics")
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=150)

    class Meta:
        ordering = ["category__name", "name"]
        unique_together = ("category", "slug")

    def __str__(self):
        return f"{self.category.name} / {self.name}"


class Question(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="questions")
    topic = models.ForeignKey(
        Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name="questions"
    )
    job_role = models.CharField(max_length=30, choices=JobRole.choices, blank=True)
    interview_type = models.CharField(
        max_length=20, choices=InterviewType.choices, default=InterviewType.TECHNICAL
    )
    difficulty = models.CharField(
        max_length=10, choices=Difficulty.choices, default=Difficulty.MEDIUM
    )

    text = models.TextField()
    expected_answer = models.TextField(blank=True)
    explanation = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category__name", "difficulty", "id"]
        indexes = [
            models.Index(fields=["job_role", "difficulty", "interview_type"]),
        ]

    def __str__(self):
        return self.text[:80]
