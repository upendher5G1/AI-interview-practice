import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("interviews", "0003_interview_programs")]

    operations = [
        migrations.CreateModel(
            name="RoundQuestion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("order", models.PositiveSmallIntegerField()),
                ("text", models.TextField()),
                ("competency", models.CharField(blank=True, max_length=100)),
                ("expected_answer", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("attempt", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="questions", to="interviews.interviewroundattempt")),
            ],
            options={"ordering": ["order"]},
        ),
        migrations.CreateModel(
            name="RoundAnswer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("answer_text", models.TextField()),
                ("score", models.FloatField(default=0, help_text="Score on a 0-10 scale")),
                ("communication_score", models.FloatField(default=0)),
                ("technical_score", models.FloatField(default=0)),
                ("confidence_score", models.FloatField(default=0)),
                ("structure_score", models.FloatField(default=0)),
                ("what_was_good", models.JSONField(blank=True, default=list)),
                ("what_was_wrong", models.JSONField(blank=True, default=list)),
                ("what_was_missing", models.JSONField(blank=True, default=list)),
                ("improved_answer", models.TextField(blank=True)),
                ("follow_up_question", models.TextField(blank=True)),
                ("used_ai", models.BooleanField(default=False)),
                ("raw_ai_response", models.JSONField(blank=True, default=dict)),
                ("submitted_at", models.DateTimeField(auto_now_add=True)),
                ("question", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="answer", to="interviews.roundquestion")),
            ],
        ),
        migrations.AddConstraint(
            model_name="roundquestion",
            constraint=models.UniqueConstraint(fields=("attempt", "order"), name="unique_round_question_order"),
        ),
    ]
