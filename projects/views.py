from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import CreateView, UpdateView
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect

from .models import Project, Feature, FeatureComment, ProjectCharge
from .forms import ProjectForm, ProjectChargeForm, FeatureForm
from django.db.models import Max, F
from django.db.models.functions import Coalesce

@login_required
def projects_dashboard(request):
    # Trae únicamente los proyectos que pertenecen al usuario autenticado
    projects = Project.objects.filter(owner=request.user).order_by('-created_at')
    
    project_id = request.GET.get('project_id')
    active_project = None
    if project_id:
        # Asegura de manera estricta que el proyecto activo pertenezca al usuario actual
        active_project = get_object_or_404(Project, id=project_id, owner=request.user)
    elif projects.exists():
        active_project = projects.first()

    # Procesar creación de comentarios de la bitácora vía POST
    if request.method == 'POST' and 'comment_text' in request.POST:
        feature_id = request.POST.get('feature_id')
        comment_text = request.POST.get('comment_text').strip()
        
        if feature_id and comment_text:
            # Asegura que la funcionalidad pertenezca a un proyecto del usuario
            feature = get_object_or_404(Feature, id=feature_id, project__owner=request.user)
            FeatureComment.objects.create(feature=feature, comment=comment_text)
            messages.success(request, "Observación añadida a la bitácora con éxito.")
            return redirect(f"{request.path}?project_id={active_project.id if active_project else ''}")

    features = []
    charges = []
    if active_project:
        # features = active_project.features.all().prefetch_related('comments').order_by('-updated_at','is_completed', 'priority')
        # features = active_project.features.all()\
        #     .prefetch_related('comments')\
        #     .annotate(ultima_nota=Max('comments__created_at'))\
        #     .order_by('-ultima_nota')
        # features = active_project.features.all()\
        # .annotate(
        #     ultima_actividad=Coalesce(
        #         Max('comments__created_at'),
        #         F('created_at')
        #     )
        # )\
        # .prefetch_related('comments')\
        # .order_by('-ultima_actividad')
        features = active_project.features.all()\
        .annotate(
            ultima_actividad=Coalesce(
                Max('comments__created_at'),
                F('created_at')
            )
        )\
        .prefetch_related('comments')\
        .order_by('is_completed', '-ultima_actividad')
        charges = active_project.charges.all().order_by('due_date')

    # Alertas próximas del radar que corresponden únicamente al dueño actual
    upcoming_alerts = ProjectCharge.objects.filter(
        project__owner=request.user, 
        is_paid=False, 
        alert_enabled=True
    ).order_by('due_date')[:5]

    context = {
        'projects': projects,
        'active_project': active_project,
        'features': features,
        'charges': charges,
        'upcoming_alerts': upcoming_alerts,
    }
    return render(request, 'projects/dashboard.html', context)


class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm 
    template_name = 'projects/project_form.html' 
    
    def form_valid(self, form):
        # Asignación automática segura del dueño tras bambalinas
        form.instance.owner = self.request.user
        messages.success(self.request, "Proyecto creado exitosamente.")
        return super().form_valid(form)
        
    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.id}"
    

class FeatureCreateView(LoginRequiredMixin, CreateView):
    model = Feature
    form_class = FeatureForm
    template_name = 'projects/feature_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = get_object_or_404(Project, id=self.kwargs.get('project_id'), owner=self.request.user)
        return context

    def form_valid(self, form):
        project_id = self.kwargs.get('project_id')
        project = get_object_or_404(Project, id=project_id, owner=self.request.user)
        form.instance.project = project
        messages.success(self.request, f"Funcionalidad '{form.instance.title}' añadida.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.kwargs.get('project_id')}"


@login_required
def toggle_feature_status(request, feature_id):
    # Validación segura del dueño de la tarea antes de modificar estado
    feature = get_object_or_404(Feature, id=feature_id, project__owner=request.user)
    feature.is_completed = not feature.is_completed
    feature.save()
    
    estado = "completada" if feature.is_completed else "marcada como pendiente"
    messages.info(request, f"Funcionalidad '{feature.title}' {estado}.")
    
    return HttpResponseRedirect(f"{reverse_lazy('projects:dashboard')}?project_id={feature.project.id}")


class ProjectChargeCreateView(LoginRequiredMixin, CreateView):
    model = ProjectCharge
    fields = ['concept', 'charge_type', 'amount', 'due_date', 'is_recurrent', 'alert_enabled']
    template_name = 'projects/charge_form.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = get_object_or_404(Project, id=self.kwargs.get('project_id'), owner=self.request.user)
        return context

    def form_valid(self, form):
        project_id = self.kwargs.get('project_id')
        project = get_object_or_404(Project, id=project_id, owner=self.request.user)
        form.instance.project = project
        messages.success(self.request, "Cobro/Servicio registrado con éxito.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.kwargs.get('project_id')}"
    

class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm  
    template_name = 'projects/project_form.html'
    
    def get_queryset(self):
        # Restringe la edición a registros de su propiedad protegiendo la URL
        return Project.objects.filter(owner=self.request.user)
        
    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.id}"


@login_required
def toggle_charge_paid(request, charge_id):
    # Valida el dueño del cobro antes de alterar estados financieros
    charge = get_object_or_404(ProjectCharge, id=charge_id, project__owner=request.user)
    charge.is_paid = not charge.is_paid
    charge.save()
    
    estado = "pagado" if charge.is_paid else "marcado como pendiente"
    messages.info(request, f"El cobro '{charge.concept}' fue {estado}.")
    return HttpResponseRedirect(f"{reverse_lazy('projects:dashboard')}?project_id={charge.project.id}")


class ProjectChargeUpdateView(LoginRequiredMixin, UpdateView):
    model = ProjectCharge
    form_class = ProjectChargeForm
    template_name = 'projects/charge_form.html' 

    def get_queryset(self):
        # Restringe la edición del cobro a registros vinculados a proyectos del usuario actual
        return ProjectCharge.objects.filter(project__owner=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = self.object.project
        return context

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.project.id}"
    
class FeatureUpdateView(LoginRequiredMixin, UpdateView):
    model = Feature
    form_class = FeatureForm
    template_name = 'projects/feature_form.html' 

    def get_queryset(self):
        return Feature.objects.filter(project__owner=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = self.object.project
        return context

    def form_valid(self, form):
        messages.success(self.request, f"Funcionalidad '{form.instance.title}' modificada con éxito.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.project.id}"