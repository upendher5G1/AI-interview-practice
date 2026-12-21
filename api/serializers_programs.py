from rest_framework import serializers

from interviews.models import InterviewProgram, InterviewRoundAttempt
from interviews.services.progression import create_program
from questions.models import IT_JOB_ROLES, NON_IT_JOB_ROLES, Difficulty, JobCategory, JobRole
from resumes.models import Resume


class InterviewRoundAttemptSerializer(serializers.ModelSerializer):
    round_name = serializers.CharField(source="get_round_type_display", read_only=True)

    class Meta:
        model = InterviewRoundAttempt
        fields = [
            "id", "round_number", "round_type", "round_name", "attempt_number",
            "status", "question_count", "score", "started_at", "completed_at",
        ]
        read_only_fields = fields


class InterviewProgramSerializer(serializers.ModelSerializer):
    rounds = InterviewRoundAttemptSerializer(source="round_attempts", many=True, read_only=True)
    resume_name = serializers.CharField(source="resume.original_filename", read_only=True)

    class Meta:
        model = InterviewProgram
        fields = [
            "id", "resume", "resume_name", "job_category", "selected_roles",
            "experience_level", "difficulty", "passing_score", "status",
            "created_at", "completed_at", "rounds",
        ]
        read_only_fields = ["id", "resume_name", "passing_score", "status", "created_at", "completed_at", "rounds"]


class CreateInterviewProgramSerializer(serializers.Serializer):
    resume_id = serializers.IntegerField(min_value=1)
    job_category = serializers.ChoiceField(choices=JobCategory.choices)
    selected_roles = serializers.ListField(
        child=serializers.ChoiceField(choices=JobRole.choices),
        allow_empty=False,
        max_length=10,
    )
    experience_level = serializers.ChoiceField(choices=InterviewProgram._meta.get_field("experience_level").choices)
    difficulty = serializers.ChoiceField(choices=Difficulty.choices, default=Difficulty.MEDIUM)
    passing_score = serializers.IntegerField(min_value=1, max_value=100, default=70)

    def validate_selected_roles(self, roles):
        if len(roles) != len(set(roles)):
            raise serializers.ValidationError("Select each job role only once.")
        category = self.initial_data.get("job_category")
        allowed = IT_JOB_ROLES if category == JobCategory.IT else NON_IT_JOB_ROLES
        invalid = [role for role in roles if role not in allowed]
        if invalid:
            raise serializers.ValidationError(
                "Selected roles must belong to the chosen IT or Non-IT category."
            )
        return roles

    def validate_resume_id(self, value):
        request = self.context["request"]
        if not Resume.objects.filter(pk=value, user=request.user).exists():
            raise serializers.ValidationError("Upload a resume before starting an interview.")
        return value

    def create(self, validated_data):
        request = self.context["request"]
        resume = Resume.objects.get(pk=validated_data.pop("resume_id"), user=request.user)
        return create_program(user=request.user, resume=resume, **validated_data)
