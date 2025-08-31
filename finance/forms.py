from django import forms
from .models import Gasto

class GastoForm(forms.ModelForm):
    class Meta:
        model = Gasto
        fields = ["tipo", "metodo", "categoria", "concepto", "monto", "mes", "anio"]
        widgets = {
            "concepto": forms.TextInput(attrs={"placeholder": "Descripción del gasto/ingreso"}),
        }

    def clean_concepto(self):
        txt = self.cleaned_data["concepto"].strip()
        if len(txt) < 2:
            raise forms.ValidationError("El concepto es demasiado corto.")
        return txt
