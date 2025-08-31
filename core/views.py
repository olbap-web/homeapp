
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

class HomeView(TemplateView):
    template_name = "core/home.html"

class AboutView(TemplateView):
    template_name = "core/about.html"

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "core/dashboard.html"