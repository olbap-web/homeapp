# finance/views.py
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView
from django.db.models import (
    Sum, Q, F, Case, When, IntegerField, Value as V
)
from django.shortcuts import redirect
from django.contrib import messages
from django.views import View
from django.db.models.functions import Coalesce

from .models import Gasto, Categoria, MetodoPago, GastoTipo, PlantillaGasto
from .forms import GastoForm, PlantillaGastoForm

from django.db.models import Prefetch


MESES = [
    (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
    (5, "Mayo"), (6, "Junio"), (7, "Julio"), (8, "Agosto"),
    (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre"),
]


class FamilyGroupMixin:
    """
    Mixin de seguridad Multi-Tenant:
    Asegura que todas las consultas y guardados se aíslen por el Grupo Familiar de la sesión activa.
    """
    def get_family_group(self):
        active_session = getattr(self.request, 'active_session', None)
        return active_session.family_group if active_session else None

    def get_queryset(self):
        qs = super().get_queryset()
        fg = self.get_family_group()
        if fg:
            return qs.filter(family_group=fg)
        return qs.none()

    def form_valid(self, form):
        fg = self.get_family_group()
        # Validamos que form tenga "instance" (ModelForm) para no romper el DeleteView
        if fg and hasattr(form, 'instance'):
            form.instance.family_group = fg
        return super().form_valid(form)


class AhorroListView(LoginRequiredMixin, FamilyGroupMixin, ListView):
    model = Gasto
    template_name = 'finance/ahorro_list.html'
    context_object_name = 'movimientos'

    def get_queryset(self):
        # super().get_queryset() ya aplica el filtro por family_group
        metodo_ahorro = MetodoPago.objects.filter(descripcion__icontains="ahorro").first()
        
        if not metodo_ahorro:
            return Gasto.objects.none()

        queryset = super().get_queryset().filter(metodo=metodo_ahorro)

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
        fg = self.get_family_group()

        totales = qs.aggregate(
            ingresos_pagados=Sum('monto', filter=Q(tipo__descripcion__icontains='ingreso', estado_pago='pagado')),
            ingresos_pendientes=Sum('monto', filter=Q(tipo__descripcion__icontains='ingreso', estado_pago='pendiente')),
            egresos_pagados=Sum('monto', filter=Q(tipo__descripcion__icontains='egreso', estado_pago='pagado')),
            egresos_pendientes=Sum('monto', filter=Q(tipo__descripcion__icontains='egreso', estado_pago='pendiente'))
        )

        context['ing_pag'] = totales['ingresos_pagados'] or 0
        context['ing_pen'] = totales['ingresos_pendientes'] or 0
        context['egr_pag'] = totales['egresos_pagados'] or 0
        context['egr_pen'] = totales['egresos_pendientes'] or 0
        
        context['balance_real'] = context['ing_pag'] - context['egr_pag']
        context['balance_proyectado'] = (context['ing_pag'] + context['ing_pen']) - (context['egr_pag'] + context['egr_pen'])

        # Filtramos los años según los gastos del grupo familiar
        context['anos_disponibles'] = Gasto.objects.filter(family_group=fg).values_list('anio', flat=True).distinct().order_by('-anio')
        context['tipos'] = GastoTipo.objects.all()
        context['categorias'] = Categoria.objects.all()
        
        return context


class GastoListView(LoginRequiredMixin, FamilyGroupMixin, ListView):
    model = Gasto
    template_name = "finance/gasto_list.html"
    paginate_by = 20

    def base_qs(self):
        # Evita la recursión y filtra por el Grupo Familiar de la sesión
        return super().get_queryset().select_related("tipo", "metodo", "categoria")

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
        anio = self._to_int_or_none(self.request.GET.get("anio"), min_value=1900, max_value=3000)
        mes = self._to_int_or_none(self.request.GET.get("mes"), min_value=1, max_value=12)
        categoria = self._to_int_or_none(self.request.GET.get("categoria"), min_value=1)
        metodo = self._to_int_or_none(self.request.GET.get("metodo"), min_value=1)
        estado_raw = self.request.GET.get("estado_pago")
        estado = estado_raw if estado_raw in ("pendiente", "parcial", "pagado") else None

        # Si el usuario no seleccionó un Año o Mes, buscamos la fecha del último gasto registrado
        if anio is None or mes is None:
            ultimo_gasto = self.base_qs().order_by("-anio", "-mes").first()
            now = timezone.now()
            
            if anio is None:
                anio =  now.year
            if mes is None:
                mes =  now.month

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
        fg = self.get_family_group()
        
        # Obtenemos los gastos aplicando el filtro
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

        # 2. Saldos por Método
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

        # 3. Egresos Totales por Método
        egresos_por_metodo = qs_total.filter(
            tipo__descripcion__iexact="egreso"
        ).values(
            metodo_nombre=F("metodo__descripcion")
        ).annotate(
            total=Sum("monto")
        ).order_by("-total")

        # 4. Totales Generales
        agg = qs_total.aggregate(
            ing_t=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='ingreso')), 0, output_field=IntegerField()),
            egr_t=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='egreso')), 0, output_field=IntegerField()),
        )

        # 5. Obtener los AÑOS DISPONIBLES dinámicamente según los datos reales del Grupo Familiar
        anos_disponibles = list(
            Gasto.objects.filter(family_group=fg)
            .values_list('anio', flat=True)
            .distinct()
            .order_by('-anio')
        )

        # Si por alguna razón no hay gastos creados aún, ponemos el año actual
        if not anos_disponibles:
            anos_disponibles = [timezone.now().year]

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
            # 'metodos': MetodoPago.objects.all(),
            'metodos': MetodoPago.objects.filter(family_group=fg),
            'anos_disponibles': anos_disponibles,
            'f_anio': anio, 
            'f_mes': mes, 
            'f_categoria': categoria, 
            'f_metodo': metodo_id, 
            'f_estado': estado
        })
        return ctx
# class GastoCreateView(LoginRequiredMixin,  FamilyGroupMixin, CreateView):
#     permission_required = "gastos.add_gasto"
#     model = Gasto
#     form_class = GastoForm
#     template_name = "finance/gasto_form.html"
#     success_url = reverse_lazy("gastos:list")
class GastoCreateView(LoginRequiredMixin,  FamilyGroupMixin, CreateView):
    permission_required = "gastos.add_gasto"
    model = Gasto
    form_class = GastoForm
    template_name = "finance/gasto_form.html"
    success_url = reverse_lazy("gastos:list")

    def get_form_kwargs(self):
        # 1. Obtén los kwargs por defecto (data, files, instance, etc.)
        kwargs = super().get_form_kwargs()
        
        # 2. Inyecta tu parámetro personalizado al diccionario
        # (Ajusta 'self.request.user.family_group' según cómo tu sistema obtenga el grupo)
        kwargs['family_group'] = self.get_family_group()
        
        # 3. Retorna los kwargs actualizados
        return kwargs


class GastoUpdateView(LoginRequiredMixin,  FamilyGroupMixin, UpdateView):
    permission_required = "gastos.change_gasto"
    model = Gasto
    form_class = GastoForm
    template_name = "finance/gasto_form.html"
    success_url = reverse_lazy("gastos:list")
    
    def get_form_kwargs(self):
            # 1. Obtén los kwargs por defecto (data, files, instance, etc.)
            kwargs = super().get_form_kwargs()
            
            # 2. Inyecta tu parámetro personalizado al diccionario
            # (Ajusta 'self.request.user.family_group' según cómo tu sistema obtenga el grupo)
            kwargs['family_group'] = self.get_family_group()
            
            # 3. Retorna los kwargs actualizados
            return kwargs
    


class GastoDeleteView(LoginRequiredMixin,  FamilyGroupMixin, DeleteView):
    permission_required = "gastos.delete_gasto"
    model = Gasto
    template_name = "finance/gasto_confirm_delete.html"
    success_url = reverse_lazy("gastos:list")


# =============================================================================
# PLANTILLAS DE GASTO
# =============================================================================

class PlantillaGastoListView(LoginRequiredMixin, FamilyGroupMixin, ListView):
    model = PlantillaGasto
    template_name = "finance/plantilla_list.html"
    context_object_name = "plantillas"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fg = self.get_family_group()
        
        # 1. Filtramos explícitamente las plantillas del grupo
        plantillas_filtradas = PlantillaGasto.objects.filter(family_group=fg)
        
        # 2. Usamos Prefetch para que la plantilla HTML solo vea las filtradas
        context['categorias_con_plantillas'] = Categoria.objects.filter(
            plantillas__family_group=fg
        ).distinct().prefetch_related(
            Prefetch('plantillas', queryset=plantillas_filtradas)
        )
        
        context['meses'] = MESES
        context['anio_actual'] = timezone.now().year
        return context

class PlantillaCreateView(LoginRequiredMixin, FamilyGroupMixin, CreateView):
    model = PlantillaGasto
    form_class = PlantillaGastoForm
    template_name = "finance/plantilla_form.html"
    success_url = reverse_lazy("gastos:plantilla_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['family_group'] = self.get_family_group()
        return kwargs


class PlantillaUpdateView(LoginRequiredMixin, FamilyGroupMixin, UpdateView):
    model = PlantillaGasto
    form_class = PlantillaGastoForm
    template_name = "finance/plantilla_form.html"
    success_url = reverse_lazy("gastos:plantilla_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['family_group'] = self.get_family_group()
        return kwargs

class GenerarGastosDesdePlantillaView(LoginRequiredMixin, View):
    """
    Genera gastos masivos únicamente desde las plantillas pertenecientes al Grupo Familiar activo.
    """
    def post(self, request, *args, **kwargs):
        mes = request.POST.get("mes")
        anio = request.POST.get("anio")
        
        fg = getattr(request.active_session, 'family_group', None) if hasattr(request, 'active_session') else None

        if not mes or not anio or not fg:
            messages.error(request, "Error de validación o no posees un grupo activo.")
            return redirect("gastos:plantilla_list")

        # SOLO leemos plantillas del grupo familiar actual
        plantillas = PlantillaGasto.objects.filter(family_group=fg, activo=True)
        creados = 0
        omitidos = 0

        for p in plantillas:
            existe = Gasto.objects.filter(
                family_group=fg,
                concepto=p.descripcion,
                mes=mes,
                anio=anio,
                categoria=p.categoria
            ).exists()

            if not existe:
                Gasto.objects.create(
                    family_group=fg, # <--- ASIGNACIÓN DEL GRUPO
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


# =============================================================================
# DASHBOARDS
# =============================================================================

class DashboardAnualView(LoginRequiredMixin, FamilyGroupMixin, ListView):
    model = Gasto
    template_name = "finance/dashboard_anual.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fg = self.get_family_group()
        
        anio_sel = int(self.request.GET.get('anio', timezone.now().year))
        mes_sel = int(self.request.GET.get('mes', timezone.now().month))

        # super().get_queryset() garantiza el aislamiento por family_group
        movimientos_mes = self.get_queryset().filter(
            anio=anio_sel, 
            mes=mes_sel
        ).select_related('categoria', 'tipo')

        totales = movimientos_mes.aggregate(
            ingresos=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='ingreso')), 0, output_field=IntegerField()),
            egresos=Coalesce(Sum('monto', filter=Q(tipo__descripcion__iexact='egreso')), 0, output_field=IntegerField()),
        )

        categorias_ingresos = []
        categorias_egresos = []

        for cat in Categoria.objects.all().order_by('descripcion'):
            items = movimientos_mes.filter(categoria=cat)
            if items.exists():
                t_ingr = items.filter(tipo__descripcion__iexact='ingreso').aggregate(ingresos=Sum('monto'))['ingresos'] or 0
                t_egr = items.filter(tipo__descripcion__iexact='egreso').aggregate(egresos=Sum('monto'))['egresos'] or 0
                
                data = {
                    'nombre': cat.descripcion,
                    'items': items,
                    'total_ingresos': t_ingr,
                    'total_egresos': t_egr,
                }
                
                if t_ingr > 0:
                    categorias_ingresos.append(data)
                if t_egr > 0:
                    categorias_egresos.append(data)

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
            'anos_disponibles': Gasto.objects.filter(family_group=fg).values_list('anio', flat=True).distinct().order_by('-anio')
        })
        return context


class DashboardAnualConsolidadoView(LoginRequiredMixin, TemplateView):
    template_name = "finance/dashboard_anual_consolidado.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fg = getattr(self.request.active_session, 'family_group', None) if hasattr(self.request, 'active_session') else None
        
        anio_sel = int(self.request.GET.get('anio', timezone.now().year))
        
        # Aislamiento explícito por Grupo Familiar
        movimientos_anio = Gasto.objects.filter(family_group=fg, anio=anio_sel)
        
        matriz_datos = {}
        for cat in Categoria.objects.exclude(descripcion__icontains="Sueldo").order_by('descripcion'):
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

        ingresos_totales = {m[0]: 0 for m in MESES}
        egresos_sin_finanza = {m[0]: 0 for m in MESES}
        
        qs_ingresos = movimientos_anio.filter(
            tipo__descripcion__iexact='ingreso'
        ).exclude(
            categoria__descripcion__icontains="Ahorro"
        ).values('mes').annotate(total=Sum('monto'))
        
        for r in qs_ingresos:
            ingresos_totales[r['mes']] = r['total']

        qs_egresos = movimientos_anio.filter(
            tipo__descripcion__iexact='egreso'
        ).exclude(
            categoria__descripcion__icontains='Finanza'
        ).values('mes').annotate(total=Sum('monto'))
        
        for r in qs_egresos:
            egresos_sin_finanza[r['mes']] = r['total']

        diferencia_mensual = {m: (ingresos_totales[m] - egresos_sin_finanza[m]) for m in range(1, 13)}

        context.update({
            'anio_sel': anio_sel,
            'matriz_datos': matriz_datos,
            'ingresos_totales': ingresos_totales,
            'egresos_sin_finanza': egresos_sin_finanza,
            'diferencia_mensual': diferencia_mensual,
            'MESES': MESES,
            'anos_disponibles': Gasto.objects.filter(family_group=fg).values_list('anio', flat=True).distinct().order_by('-anio')
        })

        return context


class MarcarComoPagadoBulkView(LoginRequiredMixin, View):
    """
    Marca gastos masivamente como pagados, asegurando que pertenezcan al grupo de la sesión.
    """
    def post(self, request, *args, **kwargs):
        gasto_ids = request.POST.getlist('gasto_ids')
        fg = getattr(request.active_session, 'family_group', None) if hasattr(request, 'active_session') else None
        
        if not gasto_ids or not fg:
            messages.warning(request, "No seleccionaste ningún gasto para actualizar.")
            return redirect(request.META.get('HTTP_REFERER', 'gastos:list'))

        # SE APLICA EL FILTRO DE SEGURIDAD family_group=fg
        actualizados = Gasto.objects.filter(
            family_group=fg,
            id__in=gasto_ids, 
            estado_pago='pendiente'
        ).update(estado_pago='pagado')

        if actualizados > 0:
            messages.success(request, f"Se marcaron {actualizados} gastos como pagados exitosamente.")
        else:
            messages.info(request, "No se realizaron cambios en los gastos seleccionados.")

        return redirect(request.META.get('HTTP_REFERER', 'gastos:list'))