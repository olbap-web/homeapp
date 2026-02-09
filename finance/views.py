# finance/views.py
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import (
    Sum,Q, F, Case, When, IntegerField, Value as V
)
from django.db.models.functions import Coalesce

from .models import Gasto, Categoria, MetodoPago, GastoTipo
from .forms import GastoForm

MESES = [
    (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
    (5, "Mayo"), (6, "Junio"), (7, "Julio"), (8, "Agosto"),
    (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre"),
]


class AhorroListView(ListView):
    model = Gasto
    template_name = 'finance/ahorro_list.html'
    context_object_name = 'movimientos'

    def get_queryset(self):
        # Buscamos el ID del método que sea ahorro para filtrar de forma más limpia
        metodo_ahorro = MetodoPago.objects.filter(descripcion__icontains="ahorro").first()
        
        if not metodo_ahorro:
            return Gasto.objects.none()

        queryset = Gasto.objects.filter(metodo=metodo_ahorro)

        # Filtros de la URL
        anio = self.request.GET.get('anio')
        tipo = self.request.GET.get('tipo')
        categoria = self.request.GET.get('categoria')

        if anio:
            queryset = queryset.filter(anio=anio)
        if tipo:
            queryset = queryset.filter(tipo_id=tipo)
        if categoria:
            queryset = queryset.filter(categoria_id=categoria)

        return queryset.order_by('-anio', '-mes', '-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Importante: usar object_list que ya está filtrado por la clase
        qs = self.object_list 

        totales = qs.aggregate(
            ingresos=Sum('monto', filter=Q(tipo__descripcion__icontains='ingreso')),
            egresos=Sum('monto', filter=Q(tipo__descripcion__icontains='egreso'))
        )

        context['total_ingresos'] = totales['ingresos'] or 0
        context['total_egresos'] = totales['egresos'] or 0
        context['balance_ahorro'] = context['total_ingresos'] - context['total_egresos']

        # Datos para los selects
        context['anos_disponibles'] = Gasto.objects.values_list('anio', flat=True).distinct().order_by('-anio')
        context['tipos'] = GastoTipo.objects.all()
        context['categorias'] = Categoria.objects.all()
        
        # Guardamos lo que el usuario filtró para rellenar el form
        context['f_anio'] = self.request.GET.get('anio', '')
        context['f_tipo'] = self.request.GET.get('tipo', '')
        context['f_categoria'] = self.request.GET.get('categoria', '')
        
        return context

class GastoListView(LoginRequiredMixin, ListView):
    model = Gasto
    template_name = "finance/gasto_list.html"
    paginate_by = 20

    def base_qs(self):
        return Gasto.objects.select_related("tipo", "metodo", "categoria")

    @staticmethod
    def _to_int_or_none(val, *, min_value=None, max_value=None):
        """
        Convierte val a int si es posible; para '', 'None', None o inválidos → None.
        Permite filtrar números con límites opcionales.
        """
        if val in (None, "", "None", "null", "Null"):
            return None
        try:
            iv = int(val)
        except (TypeError, ValueError):
            return None
        if min_value is not None and iv < min_value:
            return None
        if max_value is not None and iv > max_value:
            return None
        return iv

    def _defaults(self):
        """
        Devuelve (anio, mes, categoria_id, metodo_id, estado_pago)
        usando el mes/año actuales como defaults si no vienen válidos.
        """
        now = timezone.now()

        anio = self._to_int_or_none(self.request.GET.get("anio"), min_value=1900, max_value=3000)
        mes  = self._to_int_or_none(self.request.GET.get("mes"),  min_value=1,    max_value=12)
        categoria = self._to_int_or_none(self.request.GET.get("categoria"), min_value=1)
        metodo    = self._to_int_or_none(self.request.GET.get("metodo"),    min_value=1)

        estado_raw = self.request.GET.get("estado_pago")
        estado = estado_raw if estado_raw in ("pendiente", "parcial", "pagado") else None

        if anio is None:
            anio = now.year
        if mes is None:
            mes = now.month

        return anio, mes, categoria, metodo, estado

    def get_queryset(self):
        qs = self.base_qs()
        anio, mes, categoria, metodo, estado = self._defaults()

        filters = {}
        if anio is not None:      filters["anio"] = anio
        if mes is not None:       filters["mes"] = mes
        if categoria is not None: filters["categoria_id"] = categoria
        if metodo is not None:    filters["metodo_id"] = metodo
        if estado is not None:    filters["estado_pago"] = estado

        return qs.filter(**filters).order_by("-anio", "-mes", "-created_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs_total = self.base_qs()
        anio, mes, categoria, metodo, estado = self._defaults()

        # Reaplicar filtros para totales y reportes (con valores sanitizados)
        filters = {}
        if anio is not None:      filters["anio"] = anio
        if mes is not None:       filters["mes"] = mes
        if categoria is not None: filters["categoria_id"] = categoria
        if metodo is not None:    filters["metodo_id"] = metodo
        if estado is not None:    filters["estado_pago"] = estado
        if filters:
            qs_total = qs_total.filter(**filters)

        INT0 = V(0, output_field=IntegerField())

        ingreso_case = Case(
            When(tipo__descripcion__iexact="ingreso", then=F("monto")),
            default=INT0, output_field=IntegerField(),
        )
        # Case general de egresos (usado en totales globales y por tipo)
        egreso_case = Case(
            When(tipo__descripcion__iexact="egreso", then=F("monto")),
            default=INT0, output_field=IntegerField(),
        )
        # Egresos separados por estado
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
        UMBRAL = 900000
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
