# finance/forms.py
from django import forms
from datetime import datetime
from .models import Gasto, PlantillaGasto

# Lista de meses en español
MESES = [
    (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
    (5, "Mayo"), (6, "Junio"), (7, "Julio"), (8, "Agosto"),
    (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre"),
]

class GastoForm(forms.ModelForm):
    mes = forms.ChoiceField(choices=MESES, label="Mes")  

    class Meta:
        model = Gasto
        fields = ["tipo", "categoria", "metodo", "concepto", "monto", "mes", "anio", "estado_pago"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not self.instance.pk:
            now = datetime.now()
            self.fields["mes"].initial = now.month
            self.fields["anio"].initial = now.year

        selects = ["tipo", "categoria", "metodo", "estado_pago", "mes"]
        texts   = ["concepto"]
        nums    = ["monto", "anio"]

        for name in selects:
            self.fields[name].widget.attrs.update({"class": "form-select"})
        for name in texts:
            self.fields[name].widget.attrs.update({"class": "form-control"})
        for name in nums:
            self.fields[name].widget.attrs.update({"class": "form-control", "inputmode": "numeric"})


        
class PlantillaGastoForm(forms.ModelForm):
    class Meta:
        model = PlantillaGasto
        fields = [
            'descripcion', 'tipo', 'metodo', 
            'categoria', 'monto_estimado', 'dia_sugerido', 'activo'
        ]
        widgets = {
            'descripcion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Plan de Teléfono'}),
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'metodo': forms.Select(attrs={'class': 'form-select'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            # CAMBIO AQUÍ: Usamos TextInput para permitir separadores visuales
            'monto_estimado': forms.TextInput(attrs={
                'class': 'form-control currency-input', 
                'placeholder': '0',
                'inputmode': 'numeric'
            }),
            'dia_sugerido': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '31'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'descripcion': 'Nombre del Gasto/Ingreso',
            'tipo': 'Tipo de Movimiento',
            'metodo': 'Método de Pago Sugerido',
            'categoria': 'Categoría',
            'monto_estimado': 'Monto Aproximado',
            'dia_sugerido': 'Día de Vencimiento Sugerido',
            'activo': '¿Está activa para generación automática?',
        }

    def clean_monto_estimado(self):
        """Limpia los puntos de miles antes de guardar en la base de datos"""
        monto = self.cleaned_data.get('monto_estimado')
        if isinstance(monto, str):
            # Quitamos cualquier punto o coma para dejar solo el número
            monto = monto.replace('.', '').replace(',', '')
        return monto