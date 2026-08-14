from rest_framework import serializers

from interviews.models import InterviewAnswer, InterviewQuestion, InterviewSession


class InterviewAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewAnswer
        fields = [
            "id", "answer_text", "score", "communication_score", "technical_score",
            "confidence_score", "structure_score", "what_was_good", "what_was_wrong",
            "what_was_missing", "improved_answer", "follow_up_question", "submitted_at",
        ]


class InterviewQuestionSerializer(serializers.ModelSerializer):
    answer = InterviewAnswerSerializer(read_only=True)

    class Meta:
        model = InterviewQuestion
        fields = ["id", "question_text", "order", "asked_at", "answer"]


class InterviewSessionSerializer(serializers.ModelSerializer):
    interview_questions = InterviewQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = InterviewSession
        fields = [
            "id", "job_role", "experience_level", "difficulty", "interview_type",
            "status", "started_at", "ended_at", "overall_score", "interview_questions",
        ]


class StartInterviewSerializer(serializers.Serializer):
    job_role = serializers.CharField()
    experience_level = serializers.CharField()
    difficulty = serializers.CharField()
    interview_type = serializers.CharField()


class SubmitAnswerSerializer(serializers.Serializer):
    answer_text = serializers.CharField()
