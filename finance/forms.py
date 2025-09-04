# finance/forms.py
from django import forms
from datetime import datetime
from .models import Gasto

# Lista de meses en español
MESES = [
    (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
    (5, "Mayo"), (6, "Junio"), (7, "Julio"), (8, "Agosto"),
    (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre"),
]

class GastoForm(forms.ModelForm):
    mes = forms.ChoiceField(choices=MESES, label="Mes")  # ← Select con nombres de meses

    class Meta:
        model = Gasto
        fields = ["tipo", "categoria", "metodo", "concepto", "monto", "mes", "anio", "estado_pago"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Si es un gasto nuevo → asignar mes y año actual
        if not self.instance.pk:
            now = datetime.now()
            self.fields["mes"].initial = now.month
            self.fields["anio"].initial = now.year

        # Aplicar clases Bootstrap
        selects = ["tipo", "categoria", "metodo", "estado_pago", "mes"]
        texts   = ["concepto"]
        nums    = ["monto", "anio"]

        for name in selects:
            self.fields[name].widget.attrs.update({"class": "form-select"})
        for name in texts:
            self.fields[name].widget.attrs.update({"class": "form-control"})
        for name in nums:
            self.fields[name].widget.attrs.update({"class": "form-control", "inputmode": "numeric"})
