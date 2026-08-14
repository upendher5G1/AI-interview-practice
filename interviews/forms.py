from django import forms

from questions.models import Difficulty, InterviewType, JobRole

from .models import ExperienceLevel


class StartInterviewForm(forms.Form):
    job_role = forms.ChoiceField(choices=JobRole.choices)
    experience_level = forms.ChoiceField(choices=ExperienceLevel.choices)
    difficulty = forms.ChoiceField(choices=Difficulty.choices)
    interview_type = forms.ChoiceField(choices=InterviewType.choices)


class AnswerForm(forms.Form):
    answer_text = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 6, "placeholder": "Type your answer..."}),
        label="Your Answer",
    )
