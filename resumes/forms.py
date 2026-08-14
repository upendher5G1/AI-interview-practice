from django import forms

from .models import Resume
from .validators import validate_resume_file


class ResumeUploadForm(forms.ModelForm):
    class Meta:
        model = Resume
        fields = ["file"]

    def clean_file(self):
        uploaded_file = self.cleaned_data["file"]
        ext = validate_resume_file(uploaded_file)
        self.cleaned_data["_detected_ext"] = ext
        return uploaded_file
