from django import forms
from .models import Diagrama

class DiagramaForm(forms.ModelForm):
    class Meta:
        model = Diagrama
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }