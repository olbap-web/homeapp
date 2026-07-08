from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, CreateView, UpdateView
from django.contrib import messages
from .models import Project, Feature, FeatureComment, ProjectCharge
from .forms import ProjectForm, ProjectChargeForm

from django.urls import reverse_lazy
from django.http import HttpResponseRedirect

def projects_dashboard(request):
    projects = Project.objects.all().order_by('-created_at')
    
    project_id = request.GET.get('project_id')
    active_project = None
    if project_id:
        active_project = get_object_or_404(Project, id=project_id)
    elif projects.exists():
        active_project = projects.first()

    if request.method == 'POST' and 'comment_text' in request.POST:
        feature_id = request.POST.get('feature_id')
        comment_text = request.POST.get('comment_text').strip()
        
        if feature_id and comment_text:
            feature = get_object_or_404(Feature, id=feature_id)
            FeatureComment.objects.create(feature=feature, comment=comment_text)
            messages.success(request, "Observación añadida a la bitácora con éxito.")
            return redirect(f"{request.path}?project_id={active_project.id if active_project else ''}")

    features = []
    charges = []
    if active_project:
        features = active_project.features.all().prefetch_related('comments').order_by('is_completed', 'priority')
        charges = active_project.charges.all().order_by('due_date')

    upcoming_alerts = ProjectCharge.objects.filter(is_paid=False, alert_enabled=True).order_by('due_date')[:5]

    context = {
        'projects': projects,
        'active_project': active_project,
        'features': features,
        'charges': charges,
        'upcoming_alerts': upcoming_alerts,
    }
    return render(request, 'projects/dashboard.html', context)


class ProjectCreateView(CreateView):
    model = Project
    form_class = ProjectForm 
    template_name = 'projects/project_form.html' 
    
    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.id}"
    

class FeatureCreateView(CreateView):
    model = Feature
    fields = ['title', 'description', 'priority']
    template_name = 'projects/feature_form.html'

    def form_valid(self, form):
        project_id = self.kwargs.get('project_id')
        project = get_object_or_404(Project, id=project_id)
        form.instance.project = project
        messages.success(self.request, f"Funcionalidad '{form.instance.title}' añadida.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.kwargs.get('project_id')}"

def toggle_feature_status(request, feature_id):
    feature = get_object_or_404(Feature, id=feature_id)
    feature.is_completed = not feature.is_completed
    feature.save()
    
    estado = "completada" if feature.is_completed else "marcada como pendiente"
    messages.info(request, f"Funcionalidad '{feature.title}' {estado}.")
    
    return HttpResponseRedirect(f"{reverse_lazy('projects:dashboard')}?project_id={feature.project.id}")

class ProjectChargeCreateView(CreateView):
    model = ProjectCharge
    fields = ['concept', 'charge_type', 'amount', 'due_date', 'is_recurrent', 'alert_enabled']
    template_name = 'projects/charge_form.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = get_object_or_404(Project, id=self.kwargs.get('project_id'))
        return context

    def form_valid(self, form):
        project_id = self.kwargs.get('project_id')
        project = get_object_or_404(Project, id=project_id)
        form.instance.project = project
        messages.success(self.request, "Cobro/Servicio registrado con éxito.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.kwargs.get('project_id')}"
    
class ProjectUpdateView(UpdateView):
    model = Project
    form_class = ProjectForm  
    template_name = 'projects/project_form.html'
    
    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.id}"

def toggle_charge_paid(request, charge_id):
    charge = get_object_or_404(ProjectCharge, id=charge_id)
    charge.is_paid = not charge.is_paid
    charge.save()
    
    estado = "pagado" if charge.is_paid else "marcado como pendiente"
    messages.info(request, f"El cobro '{charge.concept}' fue {estado}.")
    return HttpResponseRedirect(f"{reverse_lazy('projects:dashboard')}?project_id={charge.project.id}")

class ProjectChargeUpdateView(UpdateView):
    model = ProjectCharge
    form_class = ProjectChargeForm
    template_name = 'projects/charge_form.html' 

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.project.id}"