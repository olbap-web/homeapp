
# Create your views here.
# from django.contrib.auth.decorators import login_required
# from django.shortcuts import render

# def home(request):
#     return render(request, "core/home.html")

# def about(request):
#     return render(request, "core/about.html")

# @login_required
# def dashboard(request):
#     return render(request, "core/dashboard.html")


from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin

from django.shortcuts import render

from django.contrib.auth.decorators import login_required
from pbl_notes.models import Note
from projects.models import ProjectCharge, Project

from django.views.generic import TemplateView
from django.shortcuts import redirect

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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        context['pinned_notes'] = Note.objects.filter(
            owner=self.request.user,
            is_pinned=True,
            is_archived=False
        ).order_by('-updated_at')

        context['upcoming_alerts'] = ProjectCharge.objects.filter(
            project__owner=self.request.user,
            is_paid=False,
            alert_enabled=True
        ).order_by('due_date')[:5]

        context['active_projects'] = Project.objects.filter(
            owner=self.request.user,
            status__in=['active', 'planning', 'maintenance']
        ).order_by('-updated_at')

        return context

def custom_404_view(request, exception=None):
    return render(request, "404.html", status=404)