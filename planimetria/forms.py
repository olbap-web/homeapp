from django import forms
from .models import Plano

class PlanoForm(forms.ModelForm):
    class Meta:
        model = Plano
        fields = ['nombre', 'escala_px_por_metro']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Primera Planta'}),
            'escala_px_por_metro': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
        }
        labels = {
            'nombre': 'Nombre del Plano',
            'escala_px_por_metro': 'Escala (Pixeles por Metro)',
        }

    def __init__(self, *args, **kwargs):
        # Extraemos el family_group igual que en tus otras apps
        self.family_group = kwargs.pop('family_group', None)
        super().__init__(*args, **kwargs)