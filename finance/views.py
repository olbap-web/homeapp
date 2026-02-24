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
        qs = self.object_list 

        # Agregación detallada por tipo y estado
        totales = qs.aggregate(
            ingresos_pagados=Sum('monto', filter=Q(tipo__descripcion__icontains='ingreso', estado_pago='pagado')),
            ingresos_pendientes=Sum('monto', filter=Q(tipo__descripcion__icontains='ingreso', estado_pago='pendiente')),
            egresos_pagados=Sum('monto', filter=Q(tipo__descripcion__icontains='egreso', estado_pago='pagado')),
            egresos_pendientes=Sum('monto', filter=Q(tipo__descripcion__icontains='egreso', estado_pago='pendiente'))
        )

        # Totales procesados (Coalesce a 0 para evitar None)
        context['ing_pag'] = totales['ingresos_pagados'] or 0
        context['ing_pen'] = totales['ingresos_pendientes'] or 0
        context['egr_pag'] = totales['egresos_pagados'] or 0
        context['egr_pen'] = totales['egresos_pendientes'] or 0
        
        # Balances
        context['balance_real'] = context['ing_pag'] - context['egr_pag']
        context['balance_proyectado'] = (context['ing_pag'] + context['ing_pen']) - (context['egr_pag'] + context['egr_pen'])

        # Mantener datos para selects
        context['anos_disponibles'] = Gasto.objects.values_list('anio', flat=True).distinct().order_by('-anio')
        context['tipos'] = GastoTipo.objects.all()
        context['categorias'] = Categoria.objects.all()
        
        return context

# class GastoListView(LoginRequiredMixin, ListView):
#     model = Gasto
#     template_name = "finance/gasto_list.html"
#     paginate_by = 20

#     def base_qs(self):
#         return Gasto.objects.select_related("tipo", "metodo", "categoria")

#     @staticmethod
#     def _to_int_or_none(val, *, min_value=None, max_value=None):
#         """
#         Convierte val a int si es posible; para '', 'None', None o inválidos → None.
#         Permite filtrar números con límites opcionales.
#         """
#         if val in (None, "", "None", "null", "Null"):
#             return None
#         try:
#             iv = int(val)
#         except (TypeError, ValueError):
#             return None
#         if min_value is not None and iv < min_value:
#             return None
#         if max_value is not None and iv > max_value:
#             return None
#         return iv

#     def _defaults(self):
#         """
#         Devuelve (anio, mes, categoria_id, metodo_id, estado_pago)
#         usando el mes/año actuales como defaults si no vienen válidos.
#         """
#         now = timezone.now()

#         anio = self._to_int_or_none(self.request.GET.get("anio"), min_value=1900, max_value=3000)
#         mes  = self._to_int_or_none(self.request.GET.get("mes"),  min_value=1,    max_value=12)
#         categoria = self._to_int_or_none(self.request.GET.get("categoria"), min_value=1)
#         metodo    = self._to_int_or_none(self.request.GET.get("metodo"),    min_value=1)

#         estado_raw = self.request.GET.get("estado_pago")
#         estado = estado_raw if estado_raw in ("pendiente", "parcial", "pagado") else None

#         if anio is None:
#             anio = now.year
#         if mes is None:
#             mes = now.month

#         return anio, mes, categoria, metodo, estado

#     def get_queryset(self):
#         qs = self.base_qs()
#         anio, mes, categoria, metodo, estado = self._defaults()

#         filters = {}
#         if anio is not None:      filters["anio"] = anio
#         if mes is not None:       filters["mes"] = mes
#         if categoria is not None: filters["categoria_id"] = categoria
#         if metodo is not None:    filters["metodo_id"] = metodo
#         if estado is not None:    filters["estado_pago"] = estado

#         return qs.filter(**filters).order_by("-anio", "-mes", "-created_at")

#     def get_context_data(self, **kwargs):
#         ctx = super().get_context_data(**kwargs)
#         qs_total = self.base_qs()
#         anio, mes, categoria, metodo, estado = self._defaults()

#         # Filtros para cálculos
#         filters = {}
#         if anio: filters["anio"] = anio
#         if mes:  filters["mes"] = mes
#         if filters: qs_total = qs_total.filter(**filters)

#         # Lógica de agrupación por categorías (Igual al Dashboard)
#         categorias_ingresos = []
#         categorias_egresos = []

#         for cat in Categoria.objects.all().order_by('descripcion'):
#             items = qs_total.filter(categoria=cat)
#             if items.exists():
#                 t_ingr = items.filter(tipo__descripcion__iexact='ingreso').aggregate(ingresos=Sum('monto'))['ingresos'] or 0
#                 t_egr = items.filter(tipo__descripcion__iexact='egreso').aggregate(egresos=Sum('monto'))['egresos'] or 0
                
#                 data = {'nombre': cat.descripcion, 'items': items, 'total_ingresos': t_ingr, 'total_egresos': t_egr}
#                 if t_ingr > 0: categorias_ingresos.append(data)
#                 if t_egr > 0: categorias_egresos.append(data)

#         # Saldos por método (Lo que quieres rescatar)
#         INT0 = V(0, output_field=IntegerField())
#         ingreso_case = Case(When(tipo__descripcion__iexact="ingreso", then=F("monto")), default=INT0, output_field=IntegerField())
#         egreso_pend_case = Case(When(tipo__descripcion__iexact="egreso", estado_pago__in=["pendiente", "parcial"], then=F("monto")), default=INT0, output_field=IntegerField())
#         egreso_pag_case = Case(When(tipo__descripcion__iexact="egreso", estado_pago="pagado", then=F("monto")), default=INT0, output_field=IntegerField())

#         saldos_por_metodo = qs_total.values(metodo_nombre=F("metodo__descripcion")).annotate(
#             ingresos=Coalesce(Sum(ingreso_case), INT0, output_field=IntegerField()),
#             egreso_pendiente=Coalesce(Sum(egreso_pend_case), INT0, output_field=IntegerField()),
#             egreso_pagado=Coalesce(Sum(egreso_pag_case), INT0, output_field=IntegerField()),
#         ).filter(ingresos__gt=0).annotate(
#             total_restante=F("ingresos") - (F("egreso_pendiente") + F("egreso_pagado")),
#         ).order_by("metodo_nombre")

#         # Totales para tarjetas superiores
#         agg = qs_total.aggregate(
#             ing_t=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='ingreso')), 0, output_field=IntegerField()),
#             egr_t=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='egreso')), 0, output_field=IntegerField()),
#         )
        
#         egresos_por_metodo = qs_total.filter(
#             tipo__descripcion__iexact="egreso"
#         ).values(
#             metodo_nombre=F("metodo__descripcion")
#         ).annotate(
#             total=Sum("monto")
#         ).order_by("-total")

#         ctx.update({
#             'categorias_ingresos': categorias_ingresos,
#             'categorias_egresos': categorias_egresos,
#             'saldos_por_metodo': saldos_por_metodo,
#             'egresos_por_metodo': egresos_por_metodo,
#             'ingresos_totales': agg['ing_t'],
#             'egresos_totales': agg['egr_t'],
#             'saldo_mes': agg['ing_t'] - agg['egr_t'],
#             'MESES': MESES,
#             'categorias': Categoria.objects.all(),
#             'metodos': MetodoPago.objects.all(),
#             'anos_disponibles': Gasto.objects.values_list('anio', flat=True).distinct().order_by('-anio'),
#             'f_anio': anio, 'f_mes': mes, 'f_categoria': categoria, 'f_metodo': metodo, 'f_estado': estado
#         })
#         return ctx
class GastoListView(LoginRequiredMixin, ListView):
    model = Gasto
    template_name = "finance/gasto_list.html"
    paginate_by = 20

    def base_qs(self):
        return Gasto.objects.select_related("tipo", "metodo", "categoria")

    @staticmethod
    def _to_int_or_none(val, *, min_value=None, max_value=None):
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
        now = timezone.now()
        anio = self._to_int_or_none(self.request.GET.get("anio"), min_value=1900, max_value=3000)
        mes = self._to_int_or_none(self.request.GET.get("mes"), min_value=1, max_value=12)
        categoria = self._to_int_or_none(self.request.GET.get("categoria"), min_value=1)
        metodo = self._to_int_or_none(self.request.GET.get("metodo"), min_value=1)
        estado_raw = self.request.GET.get("estado_pago")
        estado = estado_raw if estado_raw in ("pendiente", "parcial", "pagado") else None

        if anio is None: anio = now.year
        if mes is None: mes = now.month

        return anio, mes, categoria, metodo, estado

    def get_queryset(self):
        qs = self.base_qs()
        anio, mes, categoria, metodo, estado = self._defaults()

        filters = {}
        if anio: filters["anio"] = anio
        if mes: filters["mes"] = mes
        if categoria: filters["categoria_id"] = categoria
        if metodo: filters["metodo_id"] = metodo
        if estado: filters["estado_pago"] = estado

        return qs.filter(**filters).order_by("-anio", "-mes", "-created_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        anio, mes, categoria, metodo_id, estado = self._defaults()
        
        # IMPORTANTE: Aplicamos los mismos filtros que en el queryset para que los totales coincidan
        qs_total = self.base_qs()
        filters = {"anio": anio, "mes": mes}
        if categoria: filters["categoria_id"] = categoria
        if metodo_id: filters["metodo_id"] = metodo_id
        if estado: filters["estado_pago"] = estado
        
        qs_total = qs_total.filter(**filters)

        # 1. Agrupación por Categorías
        categorias_ingresos = []
        categorias_egresos = []
        for cat in Categoria.objects.all().order_by('descripcion'):
            items = qs_total.filter(categoria=cat)
            if items.exists():
                t_ingr = items.filter(tipo__descripcion__iexact='ingreso').aggregate(res=Sum('monto'))['res'] or 0
                t_egr = items.filter(tipo__descripcion__iexact='egreso').aggregate(res=Sum('monto'))['res'] or 0
                
                data = {'nombre': cat.descripcion, 'items': items, 'total_ingresos': t_ingr, 'total_egresos': t_egr}
                if t_ingr > 0: categorias_ingresos.append(data)
                if t_egr > 0: categorias_egresos.append(data)

        # 2. Saldos por Método (Lógica para tabla de saldos)
        INT0 = V(0, output_field=IntegerField())
        ingreso_case = Case(When(tipo__descripcion__iexact="ingreso", then=F("monto")), default=INT0, output_field=IntegerField())
        egr_pend_case = Case(When(tipo__descripcion__iexact="egreso", estado_pago__in=["pendiente", "parcial"], then=F("monto")), default=INT0, output_field=IntegerField())
        egr_pag_case = Case(When(tipo__descripcion__iexact="egreso", estado_pago="pagado", then=F("monto")), default=INT0, output_field=IntegerField())

        saldos_por_metodo = qs_total.values(metodo_nombre=F("metodo__descripcion")).annotate(
            ingresos=Coalesce(Sum(ingreso_case), INT0, output_field=IntegerField()),
            egreso_pendiente=Coalesce(Sum(egr_pend_case), INT0, output_field=IntegerField()),
            egreso_pagado=Coalesce(Sum(egr_pag_case), INT0, output_field=IntegerField()),
        ).annotate(
            total_restante=F("ingresos") - (F("egreso_pendiente") + F("egreso_pagado")),
        ).order_by("metodo_nombre")

        # 3. Nueva Agrupación: Egresos Totales por Método
        egresos_por_metodo = qs_total.filter(
            tipo__descripcion__iexact="egreso"
        ).values(
            metodo_nombre=F("metodo__descripcion")
        ).annotate(
            total=Sum("monto")
        ).order_by("-total")

        # 4. Totales Generales (Respetando filtros)
        agg = qs_total.aggregate(
            ing_t=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='ingreso')), 0, output_field=IntegerField()),
            egr_t=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='egreso')), 0, output_field=IntegerField()),
        )

        ctx.update({
            'categorias_ingresos': categorias_ingresos,
            'categorias_egresos': categorias_egresos,
            'saldos_por_metodo': saldos_por_metodo,
            'egresos_por_metodo': egresos_por_metodo,
            'ingresos_totales': agg['ing_t'],
            'egresos_totales': agg['egr_t'],
            'saldo_mes': agg['ing_t'] - agg['egr_t'],
            'MESES': MESES,
            'categorias': Categoria.objects.all(),
            'metodos': MetodoPago.objects.all(),
            'anos_disponibles': Gasto.objects.values_list('anio', flat=True).distinct().order_by('-anio'),
            'f_anio': anio, 'f_mes': mes, 'f_categoria': categoria, 'f_metodo': metodo_id, 'f_estado': estado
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
        context['categorias_con_plantillas'] = Categoria.objects.filter().distinct().prefetch_related('plantillas')
        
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
        
        # 1. Matriz Principal (La que ya tienes)
        matriz_datos = {}
        for cat in Categoria.objects.filter().exclude(
                    descripcion__icontains="Sueldo" #sueldo siempre será ingreso
                ).order_by('descripcion'):
            matriz_datos[cat.descripcion] = {m[0]: 0 for m in MESES}
            resumen = movimientos_anio.filter(
                categoria=cat, 
                tipo__descripcion__iexact="egreso"
            ).exclude(
                categoria__descripcion__icontains="Sueldo"
            ).exclude(
                categoria__descripcion__icontains="Saldo"
            ).values('mes').annotate(total=Sum('monto'))
            for r in resumen:
                matriz_datos[cat.descripcion][r['mes']] = r['total']

        # 2. Cálculos para el TFOOT
        # Inicializamos diccionarios para los 12 meses
        ingresos_totales = {m[0]: 0 for m in MESES}
        egresos_sin_finanza = {m[0]: 0 for m in MESES}
        
        # Suma de Ingresos Totales
        qs_ingresos = movimientos_anio.filter(
            tipo__descripcion__iexact='ingreso'
        ).exclude(
                categoria__descripcion__icontains="Ahorro"
            ).values('mes').annotate(total=Sum('monto'))
        for r in qs_ingresos:
            ingresos_totales[r['mes']] = r['total']

        # Suma de Egresos (Filtrando la categoría 'Finanzas' o 'Finanza')
        # Cambia 'Finanza' por el nombre exacto que tengas en tu BD
        qs_egresos = movimientos_anio.filter(
            tipo__descripcion__iexact='egreso'
        ).exclude(
            categoria__descripcion__icontains='Finanza'
        ).values('mes').annotate(total=Sum('monto'))
        
        for r in qs_egresos:
            egresos_sin_finanza[r['mes']] = r['total']

        # Cálculo de la Diferencia (Ingresos - Egresos seleccionados)
        diferencia_mensual = {m: (ingresos_totales[m] - egresos_sin_finanza[m]) for m in range(1, 13)}

        context.update({
            'anio_sel': anio_sel,
            'matriz_datos': matriz_datos,
            'ingresos_totales': ingresos_totales,
            'egresos_sin_finanza': egresos_sin_finanza,
            'diferencia_mensual': diferencia_mensual,
            'MESES': MESES,
            'anos_disponibles': Gasto.objects.values_list('anio', flat=True).distinct().order_by('-anio')
        })

        return context

