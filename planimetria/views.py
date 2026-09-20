import json
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, View, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render


# IMPORTA TU MIXIN DESDE DONDE LO TENGAS DECLARADO (Ej: core.mixins o finance.views)
from finance.views import FamilyGroupMixin 

from .models import Plano
from .forms import PlanoForm

class PlanoListView(LoginRequiredMixin, FamilyGroupMixin, ListView):
    model = Plano
    template_name = "planimetria/plano_list.html"
    context_object_name = "planos"
    # El FamilyGroupMixin ya se encarga de aislar el get_queryset()

class PlanoCreateView(LoginRequiredMixin, FamilyGroupMixin, CreateView):
    model = Plano
    form_class = PlanoForm
    template_name = "planimetria/plano_form.html"
    success_url = reverse_lazy("planimetria:list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['family_group'] = self.get_family_group()
        return kwargs

class PlanoUpdateView(LoginRequiredMixin, FamilyGroupMixin, UpdateView):
    model = Plano
    form_class = PlanoForm
    template_name = "planimetria/plano_form.html"
    success_url = reverse_lazy("planimetria:list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['family_group'] = self.get_family_group()
        return kwargs

class PlanoDeleteView(LoginRequiredMixin, FamilyGroupMixin, DeleteView):
    model = Plano
    template_name = "planimetria/plano_confirm_delete.html"
    success_url = reverse_lazy("planimetria:list")

# ---- VISTA DEL EDITOR (AJAX Y RENDER) PROTEGIDA POR EL MIXIN ----
# Asegúrate de importar DetailView si no lo tienes:

class PlanoEditorView(LoginRequiredMixin, FamilyGroupMixin, DetailView):
    model = Plano
    template_name = 'planimetria/editor.html'
    context_object_name = 'plano'

    def get_context_data(self, **kwargs):
        # Generamos el contexto normal de la vista
        context = super().get_context_data(**kwargs)
        
        # Inyectamos nuestro JSON para Fabric.js
        plano = self.object
        context['datos_graficos_json'] = json.dumps(plano.datos_graficos) if plano.datos_graficos else "{}"
        
        return context

    def post(self, request, *args, **kwargs):
        # self.get_object() pasa mágicamente por tu FamilyGroupMixin, 
        # garantizando que si el plano no es del grupo, arroje 404.
        plano = self.get_object() 
        
        try:
            data = json.loads(request.body)
            plano.datos_graficos = data.get('datos_graficos', {})
            plano.save()
            return JsonResponse({'status': 'success', 'mensaje': 'Plano guardado correctamente.'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'mensaje': str(e)}, status=400)