# finance/views.py
from decimal import Decimal
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import Sum, F, Case, When, DecimalField
from .models import Gasto
from .forms import GastoForm

class GastoListView(LoginRequiredMixin, ListView):
    model = Gasto
    template_name = "finance/gasto_list.html"
    paginate_by = 20

    def base_qs(self):
        return Gasto.objects.select_related("tipo", "metodo", "categoria")

    def get_queryset(self):
        qs = self.base_qs()
        anio = self.request.GET.get("anio")
        mes  = self.request.GET.get("mes")
        cat  = self.request.GET.get("categoria")

        if anio: qs = qs.filter(anio=anio)
        if mes:  qs = qs.filter(mes=mes)
        if cat:  qs = qs.filter(categoria_id=cat)
        return qs.order_by("-anio", "-mes", "-created_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = self.base_qs()

        # Reaplicamos los mismos filtros para los totales
        anio = self.request.GET.get("anio")
        mes  = self.request.GET.get("mes")
        cat  = self.request.GET.get("categoria")
        if anio: qs = qs.filter(anio=anio)
        if mes:  qs = qs.filter(mes=mes)
        if cat:  qs = qs.filter(categoria_id=cat)

        # Totales globales
        agg = qs.aggregate(
            total=Sum("monto"),
            total_ingresos=Sum(
                Case(
                    When(tipo__descripcion__iexact="ingreso", then=F("monto")),
                    default=0,
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                )
            ),
            total_egresos=Sum(
                Case(
                    When(tipo__descripcion__iexact="egreso", then=F("monto")),
                    default=0,
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                )
            ),
        )
        total = agg["total"] or Decimal("0")
        total_ing = agg["total_ingresos"] or Decimal("0")
        total_egr = agg["total_egresos"] or Decimal("0")
        balance = total_ing - total_egr

        # Totales por Tipo
        totales_por_tipo = (
            qs.values(nombre=F("tipo__descripcion"))
              .annotate(total=Sum("monto"))
              .order_by("nombre")
        )

        # Totales por Método (todos)
        totales_por_metodo = (
            qs.values(nombre=F("metodo__descripcion"))
              .annotate(total=Sum("monto"))
              .order_by("nombre")
        )

        # Totales por Categoría
        totales_por_categoria = (
            qs.values(nombre=F("categoria__descripcion"))
              .annotate(total=Sum("monto"))
              .order_by("nombre")
        )

        # Egresos por método (para alertas de umbral)
        egresos_por_metodo = (
            qs.filter(tipo__descripcion__iexact="egreso")
              .values(nombre=F("metodo__descripcion"))
              .annotate(total=Sum("monto"))
              .order_by("nombre")
        )
        
        UMBRAL = Decimal("1500000")
        metodos_sobre_umbral = [m for m in egresos_por_metodo if (m["total"] or 0) > UMBRAL]

        # Contexto
        ctx.update({
            "total": total,
            "total_ingresos": total_ing,
            "total_egresos": total_egr,
            "balance": balance,
            "totales_por_tipo": totales_por_tipo,
            "totales_por_metodo": egresos_por_metodo,
            "totales_por_categoria": totales_por_categoria,
            "egresos_mayores_que_ingresos": total_egr > total_ing,
            "metodos_sobre_umbral": metodos_sobre_umbral,
            "umbral_alerta": UMBRAL,
        })
        return ctx


class GastoCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    permission_required = "gastos.add_gasto"
    model = Gasto
    form_class = GastoForm
    template_name = "finance/gasto_form.html"
    success_url = reverse_lazy("gastos:list")

class GastoUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    permission_required = "gastos.change_gasto"
    model = Gasto
    form_class = GastoForm
    template_name = "finance/gasto_form.html"
    success_url = reverse_lazy("gastos:list")

class GastoDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    permission_required = "gastos.delete_gasto"
    model = Gasto
    template_name = "finance/gasto_confirm_delete.html"
    success_url = reverse_lazy("gastos:list")
