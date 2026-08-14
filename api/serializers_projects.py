from rest_framework import serializers

from projects.models import Project, ProjectQuestion


class ProjectQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectQuestion
        fields = ["id", "text", "created_at"]


class ProjectSerializer(serializers.ModelSerializer):
    generated_questions = ProjectQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Project
        fields = [
            "id", "name", "description", "technologies", "features", "role",
            "challenges", "database", "apis", "github_url", "deployment_url",
            "created_at", "updated_at", "generated_questions",
        ]
