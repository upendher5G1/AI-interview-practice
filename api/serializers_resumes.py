from rest_framework import serializers

from resumes.models import Resume, ResumeAnalysis


class ResumeAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeAnalysis
        fields = [
            "score", "ats_score", "keyword_score", "strengths", "weaknesses",
            "recommendations", "missing_keywords", "detected_skills",
            "formatting_issues", "analyzed_at",
        ]


class ResumeSerializer(serializers.ModelSerializer):
    analysis = ResumeAnalysisSerializer(read_only=True)

    class Meta:
        model = Resume
        fields = ["id", "original_filename", "file_type", "uploaded_at", "analysis"]


class ResumeUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = ["file"]

    def validate_file(self, value):
        from resumes.validators import validate_resume_file
        validate_resume_file(value)
        return value
