from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import Sum, Q

from .models import Gasto
from .forms import GastoForm

class GastoListView(LoginRequiredMixin, ListView):
    model = Gasto
    template_name = "finance/gasto_list.html"
    paginate_by = 20

    def get_queryset(self):
        qs = Gasto.objects.select_related("tipo", "metodo", "categoria")
        # filtros rápidos por ?anio=2025&mes=8&categoria=3
        anio = self.request.GET.get("anio")
        mes  = self.request.GET.get("mes")
        cat  = self.request.GET.get("categoria")
        q = Q()
        if anio: q &= Q(anio=anio)
        if mes:  q &= Q(mes=mes)
        if cat:  q &= Q(categoria_id=cat)
        return qs.filter(q)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        base_qs = self.get_queryset()
        ctx["total"] = base_qs.aggregate(total=Sum("monto"))["total"] or 0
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
