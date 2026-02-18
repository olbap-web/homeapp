# finance/views.py
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView
from django.db.models import (
    Sum,Q, F, Case, When, IntegerField, Value as V
)

from django.shortcuts import redirect
from django.contrib import messages
from django.views import View


from django.db.models.functions import Coalesce

from .models import Gasto, Categoria, MetodoPago, GastoTipo, PlantillaGasto
from .forms import GastoForm, PlantillaGastoForm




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



######


class PlantillaGastoListView(LoginRequiredMixin, ListView):
    model = PlantillaGasto
    template_name = "finance/plantilla_list.html"
    context_object_name = "plantillas"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Obtenemos las categorías que tienen al menos una plantilla activa
        context['categorias_con_plantillas'] = Categoria.objects.filter(
            plantillas__activo=True
        ).distinct().prefetch_related('plantillas')
        
        context['meses'] = MESES
        context['anio_actual'] = timezone.now().year
        return context

class PlantillaCreateView(LoginRequiredMixin, CreateView):
    model = PlantillaGasto
    form_class = PlantillaGastoForm
    template_name = "finance/plantilla_form.html"
    success_url = reverse_lazy("gastos:plantilla_list")

class PlantillaUpdateView(LoginRequiredMixin, UpdateView):
    model = PlantillaGasto
    form_class = PlantillaGastoForm
    template_name = "finance/plantilla_form.html"
    success_url = reverse_lazy("gastos:plantilla_list")


class GenerarGastosDesdePlantillaView(LoginRequiredMixin, View):
    """
    Vista procesadora que no renderiza template, solo ejecuta la lógica
    y redirige con un mensaje de éxito/error.
    """
    def post(self, request, *args, **kwargs):
        mes = request.POST.get("mes")
        anio = request.POST.get("anio")

        if not mes or not anio:
            messages.error(request, "Debes especificar mes y año.")
            return redirect("gastos:plantilla_list")

        plantillas = PlantillaGasto.objects.filter(activo=True)
        creados = 0
        omitidos = 0

        for p in plantillas:
            # VALIDACIÓN: Evitar duplicados
            # Verificamos si ya existe un gasto con la misma plantilla_id (si la agregaste)
            # o por el concepto exacto en ese mes/año.
            existe = Gasto.objects.filter(
                concepto=p.descripcion,
                mes=mes,
                anio=anio,
                categoria=p.categoria
            ).exists()

            if not existe:
                Gasto.objects.create(
                    tipo=p.tipo,
                    metodo=p.metodo,
                    categoria=p.categoria,
                    concepto=p.descripcion,
                    monto=p.monto_estimado,
                    mes=mes,
                    anio=anio,
                    estado_pago="pendiente"
                )
                creados += 1
                continue
            
            omitidos += 1

        if creados > 0:
            messages.success(request, f"¡Éxito! Se generaron {creados} gastos para el periodo {mes}/{anio}.")
        if omitidos > 0:
            messages.warning(request, f"Se omitieron {omitidos} registros que ya existían para este periodo.")
            
        return redirect("gastos:list") 

##Dashboard
class DashboardAnualView(LoginRequiredMixin, ListView):
    model = Gasto
    template_name = "finance/dashboard_anual.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Filtros de fecha
        anio_sel = int(self.request.GET.get('anio', timezone.now().year))
        mes_sel = int(self.request.GET.get('mes', timezone.now().month))

        # Queryset base del mes
        movimientos_mes = Gasto.objects.filter(
            anio=anio_sel, 
            mes=mes_sel
        ).select_related('categoria', 'tipo')

        # Totales principales
        totales = movimientos_mes.aggregate(
            ingresos=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='ingreso')), 0, output_field=IntegerField()),
            egresos=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='egreso')), 0, output_field=IntegerField()),
        )

        # Clasificación de categorías
        categorias_ingresos = []
        categorias_egresos = []
        

        for cat in Categoria.objects.all().order_by('descripcion'):
            items = movimientos_mes.filter(categoria=cat)
            if items.exists():
                # Usamos alias explícitos para evitar el KeyError 'Sum'
                t_ingr = items.filter(tipo__descripcion__iexact='ingreso').aggregate(ingresos=Sum('monto'))['ingresos'] or 0
                t_egr = items.filter(tipo__descripcion__iexact='egreso').aggregate(egresos=Sum('monto'))['egresos'] or 0
                
                data = {
                    'nombre': cat.descripcion,
                    'items': items,
                    'total_ingresos': t_ingr,
                    'total_egresos': t_egr,
                }
                
                # Solo agregamos si el total correspondiente es mayor a 0
                if t_ingr > 0:
                    categorias_ingresos.append(data)
                if t_egr > 0:
                    categorias_egresos.append(data)

        # Resumen de Egresos por Categoría (Tabla superior)
        resumen_egresos_cat = (
            movimientos_mes.filter(tipo__descripcion__iexact='egreso')
            .values(nombre=F('categoria__descripcion'))
            .annotate(total=Sum('monto'))
            .order_by('-total')
        )

        context.update({
            'anio_sel': anio_sel,
            'mes_sel': mes_sel,
            'ingresos_totales': totales['ingresos'],
            'egresos_totales': totales['egresos'],
            'saldo_mes': totales['ingresos'] - totales['egresos'],
            'categorias_ingresos': categorias_ingresos,
            'categorias_egresos': categorias_egresos,
            'resumen_egresos_cat': resumen_egresos_cat,
            'MESES': MESES,
            'anos_disponibles': Gasto.objects.values_list('anio', flat=True).distinct().order_by('-anio')
        })
        return context
    
class DashboardAnualConsolidadoView(LoginRequiredMixin, TemplateView):
    template_name = "finance/dashboard_anual_consolidado.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        anio_sel = int(self.request.GET.get('anio', timezone.now().year))
        
        movimientos_anio = Gasto.objects.filter(anio=anio_sel)

        matriz_datos = {}
        categorias = Categoria.objects.all().order_by('descripcion')
        
        for cat in categorias:
            matriz_datos[cat.descripcion] = {mes[0]: 0 for mes in MESES}
            
            resumen_mensual = (
                movimientos_anio.filter(categoria=cat)
                .values('mes')
                .annotate(total=Sum('monto'))
            )
            
            for registro in resumen_mensual:
                matriz_datos[cat.descripcion][registro['mes']] = registro['total']

        totales_por_mes = {mes[0]: 0 for mes in MESES}
        resumen_total_anio = (
            movimientos_anio.values('mes')
            .annotate(total=Sum('monto'))
        )
        for registro in resumen_total_anio:
            totales_por_mes[registro['mes']] = registro['total']

        context.update({
            'anio_sel': anio_sel,
            'matriz_datos': matriz_datos,
            'totales_por_mes': totales_por_mes,
            'MESES': MESES,
            'anos_disponibles': Gasto.objects.values_list('anio', flat=True).distinct().order_by('-anio')
        })
        return context