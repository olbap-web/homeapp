from django import forms
from .models import Plantilla, Registro, Linea

class PlantillaForm(forms.ModelForm):
    class Meta:
        model = Plantilla
        fields = ['nombre', 'orden', 'is_active']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Prop. Perfiles'}),
            'orden': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }

class LineaForm(forms.ModelForm):
    class Meta:
        model = Linea
        fields = ['nombre', 'is_active']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Bella, Soft...'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }

# Actualización del formulario de creación
class RegistroForm(forms.ModelForm):
    class Meta:
        model = Registro
        fields = ['codigo', 'linea', 'observacion']
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: F0B00M01PVC'}),
            # Django automáticamente usará un <select> para la ForeignKey
            'linea': forms.Select(attrs={'class': 'form-select'}), 
            'observacion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

# Actualización del formulario de edición
class RegistroUpdateForm(forms.ModelForm):
    class Meta:
        model = Registro
        fields = ['codigo', 'linea', 'estado', 'observacion']
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control'}),
            'linea': forms.Select(attrs={'class': 'form-select'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'observacion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }