from django import forms
from .models import Note

class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["title", "content", "is_pinned", "is_archived"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "content": forms.Textarea(attrs={"class": "form-control", "rows": 30}),
            "is_pinned": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_archived": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
