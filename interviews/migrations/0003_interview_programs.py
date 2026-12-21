import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("interviews", "0002_certificate"),
        ("questions", "0002_expand_job_roles"),
        ("resumes", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="interviewsession",
            name="job_role",
            field=models.CharField(max_length=30, choices=[
                ("python_developer", "Python Developer"),
                ("django_developer", "Django Developer"),
                ("backend_developer", "Backend Developer"),
                ("full_stack_developer", "Full Stack Developer"),
                ("software_developer", "Software Developer"),
                ("java_developer", "Java Developer"),
                ("data_analyst", "Data Analyst"),
                ("frontend_developer", "Frontend Developer"),
                ("devops_engineer", "DevOps Engineer"),
                ("qa_engineer", "QA Engineer"),
                ("data_scientist", "Data Scientist"),
                ("hr_executive", "HR Executive"),
                ("sales_executive", "Sales Executive"),
                ("marketing_executive", "Marketing Executive"),
                ("customer_support", "Customer Support"),
                ("business_analyst", "Business Analyst"),
                ("finance_executive", "Finance Executive"),
                ("operations_executive", "Operations Executive"),
            ]),
        ),
        migrations.AlterField(
            model_name="certificate",
            name="job_role",
            field=models.CharField(max_length=30, choices=[
                ("python_developer", "Python Developer"),
                ("django_developer", "Django Developer"),
                ("backend_developer", "Backend Developer"),
                ("full_stack_developer", "Full Stack Developer"),
                ("software_developer", "Software Developer"),
                ("java_developer", "Java Developer"),
                ("data_analyst", "Data Analyst"),
                ("frontend_developer", "Frontend Developer"),
                ("devops_engineer", "DevOps Engineer"),
                ("qa_engineer", "QA Engineer"),
                ("data_scientist", "Data Scientist"),
                ("hr_executive", "HR Executive"),
                ("sales_executive", "Sales Executive"),
                ("marketing_executive", "Marketing Executive"),
                ("customer_support", "Customer Support"),
                ("business_analyst", "Business Analyst"),
                ("finance_executive", "Finance Executive"),
                ("operations_executive", "Operations Executive"),
            ]),
        ),
        migrations.CreateModel(
            name="InterviewProgram",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("job_category", models.CharField(choices=[("it", "IT"), ("non_it", "Non-IT")], max_length=10)),
                ("selected_roles", models.JSONField(default=list)),
                ("experience_level", models.CharField(choices=[("fresher", "Fresher"), ("0-1", "0-1 year"), ("1-2", "1-2 years")], max_length=10)),
                ("difficulty", models.CharField(choices=[("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")], default="medium", max_length=10)),
                ("passing_score", models.PositiveSmallIntegerField(default=70)),
                ("status", models.CharField(choices=[("in_progress", "In Progress"), ("completed", "Completed")], default="in_progress", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("resume", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="interview_programs", to="resumes.resume")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="interview_programs", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="InterviewRoundAttempt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("round_number", models.PositiveSmallIntegerField()),
                ("round_type", models.CharField(choices=[("resume", "Resume Round"), ("technical", "Technical Round"), ("coding", "Coding Round"), ("hr", "HR Round"), ("manager", "Manager Round")], max_length=20)),
                ("attempt_number", models.PositiveIntegerField(default=1)),
                ("status", models.CharField(choices=[("locked", "Locked"), ("available", "Available"), ("in_progress", "In Progress"), ("passed", "Passed"), ("failed", "Failed")], default="locked", max_length=20)),
                ("question_count", models.PositiveSmallIntegerField(default=0)),
                ("score", models.FloatField(blank=True, null=True)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("program", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="round_attempts", to="interviews.interviewprogram")),
            ],
            options={"ordering": ["round_number", "attempt_number"]},
        ),
        migrations.AddConstraint(
            model_name="interviewprogram",
            constraint=models.CheckConstraint(check=models.Q(("passing_score__gte", 1), ("passing_score__lte", 100)), name="interview_program_passing_score_1_100"),
        ),
        migrations.AddConstraint(
            model_name="interviewroundattempt",
            constraint=models.UniqueConstraint(fields=("program", "round_number", "attempt_number"), name="unique_interview_round_attempt"),
        ),
        migrations.AddConstraint(
            model_name="interviewroundattempt",
            constraint=models.CheckConstraint(check=models.Q(("round_number__gte", 1), ("round_number__lte", 5)), name="interview_round_number_1_5"),
        ),
        migrations.AddConstraint(
            model_name="interviewroundattempt",
            constraint=models.CheckConstraint(check=models.Q(("score__isnull", True)) | (models.Q(("score__gte", 0)) & models.Q(("score__lte", 100))), name="interview_round_score_0_100"),
        ),
    ]
