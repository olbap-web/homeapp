# finance/views.py
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import (
    Sum, F, Case, When, IntegerField, Value as V
)
from django.db.models.functions import Coalesce

from .models import Gasto, Categoria, MetodoPago
from .forms import GastoForm

MESES = [
    (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
    (5, "Mayo"), (6, "Junio"), (7, "Julio"), (8, "Agosto"),
    (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre"),
]

class GastoListView(LoginRequiredMixin, ListView):
    model = Gasto
    template_name = "finance/gasto_list.html"
    paginate_by = 20

    def base_qs(self):
        return Gasto.objects.select_related("tipo", "metodo", "categoria")

    def _defaults(self):
        """
        Devuelve (anio, mes, categoria_id, metodo_id, estado_pago)
        con valores por defecto al mes/año actual.
        """
        now = timezone.now()
        anio = self.request.GET.get("anio") or str(now.year)
        mes  = self.request.GET.get("mes")  or str(now.month)
        categoria = self.request.GET.get("categoria")
        metodo    = self.request.GET.get("metodo")
        estado    = self.request.GET.get("estado_pago")
        return anio, mes, categoria, metodo, estado

    def get_queryset(self):
        qs = self.base_qs()
        anio, mes, categoria, metodo, estado = self._defaults()

        if anio: qs = qs.filter(anio=anio)
        if mes:  qs = qs.filter(mes=mes)
        if categoria: qs = qs.filter(categoria_id=categoria)
        if metodo:    qs = qs.filter(metodo_id=metodo)
        if estado:    qs = qs.filter(estado_pago=estado)

        return qs.order_by("-anio", "-mes", "-created_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs_total = self.base_qs()
        anio, mes, categoria, metodo, estado = self._defaults()

        # Reaplicar filtros para totales y reportes
        if anio: qs_total = qs_total.filter(anio=anio)
        if mes:  qs_total = qs_total.filter(mes=mes)
        if categoria: qs_total = qs_total.filter(categoria_id=categoria)
        if metodo:    qs_total = qs_total.filter(metodo_id=metodo)
        if estado:    qs_total = qs_total.filter(estado_pago=estado)

        INT0 = V(0, output_field=IntegerField())

        ingreso_case = Case(
            When(tipo__descripcion__iexact="ingreso", then=F("monto")),
            default=INT0, output_field=IntegerField(),
        )
        # ✅ Case general de egresos (usado en totales globales y por tipo)
        egreso_case = Case(
            When(tipo__descripcion__iexact="egreso", then=F("monto")),
            default=INT0, output_field=IntegerField(),
        )
        # ✅ Egresos separados por estado
        egreso_pend_case = Case(
            When(tipo__descripcion__iexact="egreso", estado_pago__in=["pendiente", "parcial"], then=F("monto")),
            default=INT0, output_field=IntegerField(),
        )
        egreso_pag_case = Case(
            When(tipo__descripcion__iexact="egreso", estado_pago="pagado", then=F("monto")),
            default=INT0, output_field=IntegerField(),
        )

        # Totales globales
        agg = qs_total.aggregate(
            total=Coalesce(Sum("monto"), INT0, output_field=IntegerField()),
            total_ingresos=Coalesce(Sum(ingreso_case), INT0, output_field=IntegerField()),
            total_egresos=Coalesce(Sum(egreso_case), INT0, output_field=IntegerField()),
        )
        total = agg["total"]
        total_ing = agg["total_ingresos"]
        total_egr = agg["total_egresos"]
        balance = total_ing - total_egr

        # Totales por agrupaciones
        totales_por_tipo = (
            qs_total.values(nombre=F("tipo__descripcion"))
                    .annotate(total=Coalesce(Sum("monto"), INT0, output_field=IntegerField()))
                    .order_by("nombre")
        )
        # Solo EGRESOS por método (como pediste)
        totales_por_metodo = (
            qs_total.filter(tipo__descripcion__iexact="egreso")
                    .values(nombre=F("metodo__descripcion"))
                    .annotate(total=Coalesce(Sum("monto"), INT0, output_field=IntegerField()))
                    .order_by("nombre")
        )
        totales_por_categoria = (
            qs_total.values(nombre=F("categoria__descripcion"))
                    .annotate(total=Coalesce(Sum("monto"), INT0, output_field=IntegerField()))
                    .order_by("nombre")
        )

        # SALDOS POR MÉTODO — ingresos vs egresos (pendiente/pagado) y restante
        saldos_por_metodo = (
            qs_total.values(metodo_nombre=F("metodo__descripcion"))
                    .annotate(
                        ingresos=Coalesce(Sum(ingreso_case), INT0, output_field=IntegerField()),
                        egreso_pendiente=Coalesce(Sum(egreso_pend_case), INT0, output_field=IntegerField()),
                        egreso_pagado=Coalesce(Sum(egreso_pag_case), INT0, output_field=IntegerField()),
                    )
                    .filter(ingresos__gt=0)  # Solo métodos con ingresos
                    .annotate(
                        egresos=F("egreso_pendiente") + F("egreso_pagado"),
                        total_restante=F("ingresos") - (F("egreso_pendiente") + F("egreso_pagado")),
                    )
                    .order_by("metodo_nombre")
        )

        # SALDOS POR TIPO — ingresos/egresos y restante (Ingreso/Egreso)
        saldos_por_tipo = (
            qs_total.values(tipo_nombre=F("tipo__descripcion"))
                    .annotate(
                        ingresos=Coalesce(Sum(ingreso_case), INT0, output_field=IntegerField()),
                        egresos=Coalesce(Sum(egreso_case), INT0, output_field=IntegerField()),
                    )
                    .annotate(total_restante=F("ingresos") - F("egresos"))
                    .order_by("tipo_nombre")
        )

        # Pendientes (estado)
        pendientes = qs_total.filter(estado_pago="pendiente").order_by("-updated_at", "-created_at")[:100]

        # Umbral egresos por método (para alerta)
        egresos_por_metodo = (
            qs_total.filter(tipo__descripcion__iexact="egreso")
                    .values(nombre=F("metodo__descripcion"))
                    .annotate(total=Coalesce(Sum("monto"), INT0, output_field=IntegerField()))
                    .order_by("nombre")
        )
        UMBRAL = 850000
        metodos_sobre_umbral = [m for m in egresos_por_metodo if (m["total"] or 0) > UMBRAL]

        # Datos para selects
        categorias = Categoria.objects.only("id", "descripcion").order_by("descripcion")
        metodos = MetodoPago.objects.only("id", "descripcion").order_by("descripcion")
        anos_qs = Gasto.objects.values_list("anio", flat=True).distinct().order_by("-anio")
        anos_disponibles = list(anos_qs)  # evitar ambigüedad en booleanos de QuerySet
        if not anos_disponibles:
            anos_disponibles = [int(anio)]

        ctx.update({
            # Totales
            "total": total,
            "total_ingresos": total_ing,
            "total_egresos": total_egr,
            "balance": balance,

            # Agrupaciones
            "totales_por_tipo": totales_por_tipo,
            "totales_por_metodo": totales_por_metodo,
            "totales_por_categoria": totales_por_categoria,

            # Alertas
            "egresos_mayores_que_ingresos": total_egr > total_ing,
            "metodos_sobre_umbral": metodos_sobre_umbral,
            "umbral_alerta": UMBRAL,

            # Saldos
            "saldos_por_metodo": saldos_por_metodo,
            "saldos_por_tipo": saldos_por_tipo,

            # Pendientes
            "pendientes": pendientes,

            # Selects y defaults (mes/año actual por defecto)
            "MESES": MESES,
            "categorias": categorias,
            "metodos": metodos,
            "anos_disponibles": anos_disponibles,
            "f_anio": int(anio) if anio else None,
            "f_mes": int(mes) if mes else None,
            "f_categoria": int(categoria) if categoria else None,
            "f_metodo": int(metodo) if metodo else None,
            "f_estado": estado or "",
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
