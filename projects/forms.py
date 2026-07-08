from django import forms
from .models import Project, ProjectCharge, Feature

class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['title', 'client_name', 'description', 'status', 'deadline']
        widgets = {
            'deadline': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date'}
            ),
        }
        labels = {
            'title': 'Nombre del Proyecto',
            'client_name': 'Nombre del Cliente',
            'description': 'Descripción',
            'status': 'Estado',
            'deadline': 'Fecha de Entrega',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({'class': 'form-select form-select-sm'})
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': 'form-check-input'})
            else:
                field.widget.attrs.update({'class': 'form-control form-control-sm'})
                
class ProjectChargeForm(forms.ModelForm):
    class Meta:
        model = ProjectCharge
        fields = ['concept', 'amount', 'due_date', 'charge_type', 'is_recurrent', 'alert_enabled', 'is_paid']
        widgets = {
            'due_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }
        labels = {
            'concept': 'Nombre de la Alerta',
            'amount': 'Valor',
            'due_date': 'Fecha Cobro',
            'charge_type': 'Tipo',
            'is_recurrent': 'Es Válido',
            'alert_enabled': 'Habilitar Alerta',
            'is_paid': 'Está Pagado',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({'class': 'form-select form-select-sm'})
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': 'form-check-input'})
            else:
                field.widget.attrs.update({'class': 'form-control form-control-sm'})
                
                
                
class FeatureForm(forms.ModelForm):
    PRIORITY_CHOICES = [
        (1, 'Alta'),
        (2, 'Media'),
        (3, 'Baja'),
    ]

    # Sobrescribimos el campo priority para forzar el uso de un Select con texto
    priority = forms.ChoiceField(
        choices=PRIORITY_CHOICES,
        label='Prioridad',
        widget=forms.Select()
    )

    class Meta:
        model = Feature
        fields = ['title', 'description', 'priority']
        labels = {
            'title': 'Título de la Funcionalidad',
            'description': 'Descripción o Requerimiento',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Inyección dinámica de clases de Bootstrap 5
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({'class': 'form-select form-select-sm'})
            else:
                field.widget.attrs.update({'class': 'form-control form-control-sm'})