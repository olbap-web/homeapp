from datetime import date, timedelta
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, redirect
from django.db.models import Sum

from pbl_notes.models import Note
from projects.models import ProjectCharge, Project
from tareas.models import Tarea  # Importamos el modelo Tarea

from finance.models import Gasto

# from core.models import Session

class HomeView(TemplateView):
    template_name = 'core/home.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard') 
        return super().dispatch(request, *args, **kwargs)

class AboutView(TemplateView):
    template_name = "core/about.html"


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'core/dashboard.html'
    
    def get_family_group(self):
        active_session = getattr(self.request, 'active_session', None)
        return active_session.family_group if active_session else None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hoy = date.today()
        limite_7_dias = hoy + timedelta(days=7)
        
        # 1. Notas ancladas
        context['pinned_notes'] = Note.objects.filter(
            owner=self.request.user,
            is_pinned=True,
            is_archived=False
        ).order_by('-updated_at')

        # 2. Alertas de proyectos
        context['upcoming_alerts'] = ProjectCharge.objects.filter(
            project__owner=self.request.user,
            is_paid=False,
            alert_enabled=True
        ).order_by('due_date')[:5]

        # 3. Proyectos activos
        context['active_projects'] = Project.objects.filter(
            owner=self.request.user,
            status__in=['active', 'planning', 'maintenance']
        ).order_by('-updated_at')

        # 4. TAREAS PENDIENTES (Hoy + Próximos 7 días)
        # Filtra tareas asignadas al usuario que no estén completadas dentro del rango
        tareas_proximas = Tarea.objects.filter(
            asignados=self.request.user,
            completada=False,
            fecha__gte=hoy,
            fecha__lte=limite_7_dias
        ).prefetch_related('asignados').order_by('fecha', 'creado_en')

        # Tareas atrasadas (por si alguna quedó pendiente de días anteriores)
        tareas_atrasadas = Tarea.objects.filter(
            asignados=self.request.user,
            completada=False,
            fecha__lt=hoy
        ).count()

        context['upcoming_tasks'] = tareas_proximas
        context['overdue_tasks_count'] = tareas_atrasadas
        context['today'] = hoy

        # ---------------------------------------------------------
        # 5. NUEVO: GASTOS PENDIENTES DEL MES ACTUAL
        # ---------------------------------------------------------
        # NOTA: Ajusta el filtro de `family_group` dependiendo de 
        # cómo vincules a tu usuario con el FamilyGroup.
        gastos_pendientes = Gasto.objects.filter(
            mes=hoy.month,
            anio=hoy.year,
            estado_pago='pendiente',
            family_group=self.get_family_group() 
        ).select_related('categoria')

        # Calculamos el total de dinero pendiente
        total_pendientes = gastos_pendientes.aggregate(total=Sum('monto'))['total'] or 0

        context['gastos_pendientes'] = gastos_pendientes
        context['total_pendientes'] = total_pendientes

        return context

def custom_404_view(request, exception=None):
    return render(request, "404.html", status=404)