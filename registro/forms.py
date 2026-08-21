from django import forms
from .models import Plantilla, Registro

class PlantillaForm(forms.ModelForm):
    class Meta:
        model = Plantilla
        fields = ['nombre', 'orden', 'is_active']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Prop. Perfiles'}),
            'orden': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }

class RegistroForm(forms.ModelForm):
    class Meta:
        model = Registro
        fields = ['codigo', 'linea', 'observacion']
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: F0B00M01PVC'}),
            'linea': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Bella'}),
            'observacion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class RegistroUpdateForm(forms.ModelForm):
    class Meta:
        model = Registro
        fields = ['codigo', 'linea', 'estado', 'observacion']
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control'}),
            'linea': forms.TextInput(attrs={'class': 'form-control'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'observacion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }