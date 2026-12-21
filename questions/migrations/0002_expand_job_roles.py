from django.db import migrations, models


ROLE_CHOICES = [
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
]


class Migration(migrations.Migration):
    dependencies = [("questions", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="question",
            name="job_role",
            field=models.CharField(blank=True, choices=ROLE_CHOICES, max_length=30),
        ),
    ]
