from django import forms


class CodeSubmissionForm(forms.Form):
    code = forms.CharField(widget=forms.Textarea(attrs={"rows": 14, "class": "font-monospace"}))
