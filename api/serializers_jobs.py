from rest_framework import serializers

from jobs.models import JobDescription, JobMatch


class JobDescriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobDescription
        fields = ["id", "title", "raw_text", "parsed_skills", "created_at"]
        read_only_fields = ["parsed_skills"]


class JobMatchSerializer(serializers.ModelSerializer):
    resume_filename = serializers.CharField(source="resume.original_filename", read_only=True)
    job_title = serializers.CharField(source="job_description.title", read_only=True)

    class Meta:
        model = JobMatch
        fields = [
            "id", "resume", "resume_filename", "job_description", "job_title",
            "match_percentage", "matching_skills", "missing_skills", "important_keywords",
            "recommended_skills_to_learn", "resume_improvements", "interview_topics",
            "priority_high", "priority_medium", "priority_low", "matched_at",
        ]


class JobMatchCreateSerializer(serializers.Serializer):
    resume_id = serializers.IntegerField()
    title = serializers.CharField(required=False, allow_blank=True)
    raw_text = serializers.CharField()
