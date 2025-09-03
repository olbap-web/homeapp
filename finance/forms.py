# forms.py
from django import forms
from .models import Gasto

class GastoForm(forms.ModelForm):
    class Meta:
        model = Gasto
        fields = ["tipo", "categoria", "metodo", "concepto", "monto", "mes", "anio"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        selects = ["tipo", "categoria", "metodo"]
        texts   = ["concepto"]
        nums    = ["monto", "mes", "anio"]

        for name in selects:
            self.fields[name].widget.attrs.update({"class": "form-select"})
        for name in texts:
            self.fields[name].widget.attrs.update({"class": "form-control"})
        for name in nums:
            self.fields[name].widget.attrs.update({"class": "form-control", "inputmode": "numeric"})
