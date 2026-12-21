from rest_framework import serializers

from interviews.models import RoundAnswer, RoundQuestion


class RoundQuestionSerializer(serializers.ModelSerializer):
    answered = serializers.SerializerMethodField()
    answer_id = serializers.SerializerMethodField()

    class Meta:
        model = RoundQuestion
        fields = ["id", "order", "text", "competency", "answered", "answer_id"]
        read_only_fields = fields

    def get_answered(self, obj):
        return hasattr(obj, "answer")

    def get_answer_id(self, obj):
        return obj.answer.pk if hasattr(obj, "answer") else None


class SubmitRoundAnswerSerializer(serializers.Serializer):
    answer_text = serializers.CharField(trim_whitespace=True, allow_blank=False, max_length=20000)


class RoundAnswerFeedbackSerializer(serializers.ModelSerializer):
    question_id = serializers.IntegerField(source="question_id", read_only=True)

    class Meta:
        model = RoundAnswer
        fields = [
            "id", "question_id", "answer_text", "score", "communication_score",
            "technical_score", "confidence_score", "structure_score", "what_was_good",
            "what_was_wrong", "what_was_missing", "improved_answer",
            "follow_up_question", "used_ai", "submitted_at",
        ]
        read_only_fields = fields
