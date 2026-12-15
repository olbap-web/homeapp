from django import forms
from django.contrib.auth.models import User

from .models import Feature, Project, ProjectCharge


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = [
            'title',
            'project_manager',
            'client_name',
            'description',
            'status',
            'deadline',
        ]
        widgets = {
            'deadline': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date'}
            ),
        }
        labels = {
            'title': 'Nombre del Proyecto',
            'project_manager': 'Jefe de Proyecto',
            'client_name': 'Nombre del Cliente',
            'description': 'Descripción',
            'status': 'Estado',
            'deadline': 'Fecha de Entrega',
        }

    def __init__(self, *args, user=None, family_group=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.family_group = family_group or (
            getattr(self.instance, 'family_group', None) if self.instance else None
        )

        # Usuarios elegibles como jefe de proyecto según el grupo familiar activo
        eligible_user_ids = set()
        if user and user.is_authenticated:
            eligible_user_ids.add(user.id)

        if self.family_group:
            if self.family_group.owner_id:
                eligible_user_ids.add(self.family_group.owner_id)
            eligible_user_ids.update(
                self.family_group.members.values_list('id', flat=True)
            )
            eligible_user_ids.update(
                self.family_group.memberships.filter(is_active=True).values_list('user_id', flat=True)
            )

        if self.instance and self.instance.pk and self.instance.project_manager_id:
            eligible_user_ids.add(self.instance.project_manager_id)

        # self.fields['project_manager'].queryset = User.objects.filter(
        #     id__in=eligible_user_ids
        # ).order_by('username')
        self.fields['project_manager'].queryset = User.objects.filter(
            id__in=eligible_user_ids
        ).order_by('first_name', 'username')

        self.fields['project_manager'].label_from_instance = (
            lambda u: (u.first_name +' '+u.last_name  or "").strip() or u.username 
        )

        if not self.instance.pk and user and not self.initial.get('project_manager'):
            self.fields['project_manager'].initial = user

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
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({'class': 'form-select form-select-sm'})
            else:
                field.widget.attrs.update({'class': 'form-control form-control-sm'})