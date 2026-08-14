from django import forms

from resumes.models import Resume

from .models import JobDescription


class JobDescriptionForm(forms.ModelForm):
    resume = forms.ModelChoiceField(queryset=Resume.objects.none(), label="Resume to match against")

    class Meta:
        model = JobDescription
        fields = ["title", "raw_text"]
        widgets = {
            "raw_text": forms.Textarea(attrs={"rows": 10, "placeholder": "Paste the job description here..."}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["resume"].queryset = Resume.objects.filter(user=user)
