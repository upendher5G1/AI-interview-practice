from rest_framework import serializers

from coding.models import CodingProblem, CodingSubmission


class CodingProblemListSerializer(serializers.ModelSerializer):
    class Meta:
        model = CodingProblem
        fields = ["id", "title", "slug", "category", "difficulty"]


class CodingProblemDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = CodingProblem
        fields = [
            "id", "title", "slug", "category", "difficulty", "statement",
            "example_input", "example_output", "starter_code",
        ]


class CodingSubmissionSerializer(serializers.ModelSerializer):
    code = serializers.CharField(max_length=20000, trim_whitespace=False)
    problem_title = serializers.CharField(source="problem.title", read_only=True)

    class Meta:
        model = CodingSubmission
        fields = ["id", "problem", "problem_title", "code", "passed", "result", "submitted_at"]
        read_only_fields = ["passed", "result"]
