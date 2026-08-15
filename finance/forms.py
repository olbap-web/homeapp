# finance/forms.py
from django import forms
from datetime import datetime
from .models import Gasto, PlantillaGasto

from families.models import FamilyGroup

from .models import MetodoPago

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

    def __init__(self, *args, family_group=None, **kwargs):
        super().__init__(*args, **kwargs)
        if family_group:
            # 🔒 FILTRO CLAVE: Solo métodos de pago del grupo familiar actual
            self.fields['metodo'].queryset = MetodoPago.objects.filter(family_group=family_group)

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
            'monto_estimado': forms.TextInput(attrs={
                'class': 'form-control', 
                'id': 'id_monto_estimado', # ID específico para el script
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

    def __init__(self, *args, **kwargs):
        # 1. Extraemos el 'family_group' de los kwargs (usamos pop para que no rompa el super init)
        family_group = kwargs.pop('family_group', None)
        
        # 2. Inicializamos el formulario normal
        super().__init__(*args, **kwargs)
        
        # 3. Si viene el family_group, filtramos el queryset del campo 'metodo'
        if family_group:
            self.fields['metodo'].queryset = self.fields['metodo'].queryset.filter(family_group=family_group)
            
            # Opcional: También puedes filtrar la categoría si es que las categorías pertenecen a grupos familiares
            # self.fields['categoria'].queryset = self.fields['categoria'].queryset.filter(family_group=family_group)
    
    
    def clean_monto_estimado(self):
        """Limpia los puntos de miles antes de guardar en la base de datos"""
        monto = self.cleaned_data.get('monto_estimado')
        if isinstance(monto, str):
            monto = monto.replace('.', '').replace(',', '')
        return monto