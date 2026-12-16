from datetime import date, timedelta
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, redirect
from django.db.models import Sum

from pbl_notes.models import Note
from projects.models import ProjectCharge, Project
from tareas.models import Tarea  # Importamos el modelo Tarea

from finance.models import Gasto

from families.models import FamilyGroupApp

from apps.models import App

from .models import CVProfile


from django.contrib.auth.models import User


class CVView(TemplateView):
    template_name = 'core/cv.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Obtenemos el CV del usuario actual (si es para ti mismo)
        # Si quieres que el CV sea público, podrías buscar por username: 
        # profile = CVProfile.objects.filter(user__username='pablo').first()
        
        user = User.objects.filter(username='190344762').first()
        
        
        profile = CVProfile.objects.filter(user=user).first()
        
        
        if profile:
            context['profile'] = profile
            context['experiences'] = profile.experiences.all()
            context['educations'] = profile.educations.all()
            context['tech_skills'] = profile.skills.filter(category='TECH')
            context['cloud_skills'] = profile.skills.filter(category='CLOUD')
            context['project_highlights'] = profile.project_highlights.all()
            
        return context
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
        grupo_familiar = self.get_family_group()
        
        # 1. Obtener los códigos o nombres de las aplicaciones permitidas para este grupo.
        # Ajusta esta línea según cómo tengas relacionada la base de datos.
        # Ejemplo: apps_permitidas = grupo_familiar.aplicaciones.values_list('codigo', flat=True)
        # apps_permitidas = ['finanzas', 'tareas', 'notas', 'proyectos'] # Reemplaza por tu query real
        
        apps_permitidas = App.get_navbar_menu(grupo_familiar).values_list('url', flat=True)
        
        widgets = [] # Aquí guardaremos los HTML que el usuario tiene permitido ver

        # Si no hay grupo familiar, devolvemos el dashboard vacío
        if not grupo_familiar or not apps_permitidas:
            context['widgets'] = widgets
            return context
        # 5. PROYECTOS (Verificamos si alguna URL permitida contiene 'projects')
        if any('projects' in url for url in apps_permitidas):
            context['active_projects'] = Project.objects.filter(
                family_group=grupo_familiar, status__in=['active', 'planning', 'maintenance']
            ).order_by('-updated_at')
            widgets.append('core/widgets/proyectos.html')
        

        # 2. FINANZAS (Verificamos si alguna URL permitida contiene 'gastos')
        if any('gastos' in url for url in apps_permitidas):
            gastos_pendientes = Gasto.objects.filter(
                mes=hoy.month,
                anio=hoy.year,
                estado_pago='pendiente',
                family_group=grupo_familiar 
            ).select_related('categoria')
            
            context['gastos_pendientes'] = gastos_pendientes
            context['total_pendientes'] = gastos_pendientes.aggregate(total=Sum('monto'))['total'] or 0
            widgets.append('core/widgets/finanzas.html')

        # 3. TAREAS (Verificamos si alguna URL permitida contiene 'tareas')
        if any('tareas' in url for url in apps_permitidas):
            limite_7_dias = hoy + timedelta(days=7)
            context['upcoming_tasks'] = Tarea.objects.filter(
                asignados=self.request.user,
                completada=False,
                fecha__gte=hoy,
                fecha__lte=limite_7_dias
            ).prefetch_related('asignados').order_by('fecha', 'creado_en')
            
            context['overdue_tasks_count'] = Tarea.objects.filter(
                asignados=self.request.user, completada=False, fecha__lt=hoy
            ).count()
            context['today'] = hoy
            widgets.append('core/widgets/tareas.html')

        # 4. NOTAS (Verificamos si alguna URL permitida contiene 'notes' o 'notas')
        if any('notes' in url or 'notas' in url for url in apps_permitidas):
            context['pinned_notes'] = Note.objects.filter(
                owner=self.request.user, is_pinned=True, is_archived=False
            ).order_by('-updated_at')
            widgets.append('core/widgets/notas.html')

        
        # Enviamos la lista de HTMLs a renderizar
        context['widgets'] = widgets
        return context

def custom_404_view(request, exception=None):
    return render(request, "404.html", status=404)