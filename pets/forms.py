from django import forms
from django.forms import inlineformset_factory
from .models import Pet, Treatment, TreatmentMedication, Appointment, Attachment


class PetForm(forms.ModelForm):
    class Meta:
        model = Pet
        fields = ['name','species','breed','sex','birth_date','color','microchip'] 
        widgets = {
            'birth_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

    # opcional: añadir clases bootstrap a todos los campos
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            if not isinstance(f.widget, forms.CheckboxInput):
                f.widget.attrs.setdefault('class', 'form-control')

class TreatmentForm(forms.ModelForm):
    class Meta:
        model = Treatment
        fields = ['pet','diagnosis','notes','start_date','end_date','status']

TreatmentMedFormSet = inlineformset_factory(
    Treatment, TreatmentMedication,
    fields=['medication','dose','route','frequency','duration_days','notes'],
    extra=1, can_delete=True
)

AttachmentFormSet = inlineformset_factory(
    Treatment, Attachment,
    fields=['file','description'],
    extra=1, can_delete=True
)

class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['pet','reason','datetime','place','status','related_treatment','attended_by','notes']
        widgets = {
            'datetime': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():
            w = field.widget

            # Selects -> form-select
            if isinstance(w, (forms.Select, forms.SelectMultiple)):
                existing = w.attrs.get('class', '')
                w.attrs['class'] = f"{existing} form-select".strip()

            # Checkbox -> form-check-input
            elif isinstance(w, forms.CheckboxInput):
                existing = w.attrs.get('class', '')
                w.attrs['class'] = f"{existing} form-check-input".strip()

            # Textarea -> form-control + rows
            elif isinstance(w, forms.Textarea):
                existing = w.attrs.get('class', '')
                w.attrs['class'] = f"{existing} form-control".strip()
                w.attrs.setdefault('rows', 3)

            # Inputs normales -> form-control
            else:
                existing = w.attrs.get('class', '')
                w.attrs['class'] = f"{existing} form-control".strip()