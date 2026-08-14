from rest_framework import serializers

from questions.models import Category, Question, Topic


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description"]


class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ["id", "name", "slug", "category"]


class QuestionSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Question
        fields = [
            "id", "category", "category_name", "topic", "job_role",
            "interview_type", "difficulty", "text", "expected_answer", "explanation",
        ]
