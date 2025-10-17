from django.shortcuts import render

# Create your views here.
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import generic

from django.contrib import messages

from django.db.models import Q

from .models import Pet, Treatment, Appointment
from .forms import PetForm, TreatmentForm, TreatmentMedFormSet, AttachmentFormSet, AppointmentForm

# --- Mascotas ---
class PetListView(LoginRequiredMixin, generic.ListView):
    model = Pet
    template_name = 'pets/pet_list.html'

    def get_queryset(self):
        # Responsable o miembro de un grupo que contiene la mascota
        user = self.request.user
        return Pet.objects.filter(Q(owner=user) | Q(groups__members=user)).distinct()

# class PetCreateView(LoginRequiredMixin, generic.CreateView):
#     model = Pet
#     form_class = PetForm
#     template_name = 'pets/pet_form.html'
#     success_url = reverse_lazy('pets:pet_list')

#     def form_valid(self, form):
#         form.instance.owner = self.request.user
#         return super().form_valid(form)

class PetCreateView(generic.CreateView):
    model = Pet
    form_class = PetForm
    template_name = 'pets/pet_form.html'
    success_url = reverse_lazy('pets:pet_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, "Mascota creada con éxito.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Revisa los errores del formulario.")
        return super().form_invalid(form)
    
class PetDetailView(LoginRequiredMixin, generic.DetailView):
    model = Pet
    template_name = 'pets/pet_detail.html'

def treatment_create(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.method == 'POST':
        form = TreatmentForm(request.POST)
        if form.is_valid():
            treatment = form.save(commit=False)
            treatment.created_by = request.user
            treatment.save()
            med_fs = TreatmentMedFormSet(request.POST, instance=treatment)
            att_fs = AttachmentFormSet(request.POST, request.FILES, instance=treatment)
            if med_fs.is_valid() and att_fs.is_valid():
                med_fs.save()
                att_fs.save()
                return redirect('pets:pet_detail', pk=treatment.pet_id)
    else:
        form = TreatmentForm()
        med_fs = TreatmentMedFormSet()
        att_fs = AttachmentFormSet()
    return render(request, 'pets/treatment_form.html', {'form': form, 'med_fs': med_fs, 'att_fs': att_fs})

def treatment_update(request, pk):
    treatment = get_object_or_404(Treatment, pk=pk)
    if not request.user.is_authenticated:
        return redirect('login')
    if request.method == 'POST':
        form = TreatmentForm(request.POST, instance=treatment)
        med_fs = TreatmentMedFormSet(request.POST, instance=treatment)
        att_fs = AttachmentFormSet(request.POST, request.FILES, instance=treatment)
        if form.is_valid() and med_fs.is_valid() and att_fs.is_valid():
            form.save()
            med_fs.save()
            att_fs.save()
            return redirect('pets:pet_detail', pk=treatment.pet_id)
    else:
        form = TreatmentForm(instance=treatment)
        med_fs = TreatmentMedFormSet(instance=treatment)
        att_fs = AttachmentFormSet(instance=treatment)
    return render(request, 'pets/treatment_form.html', {'form': form, 'med_fs': med_fs, 'att_fs': att_fs})

# --- Citas ---
class AppointmentListView(LoginRequiredMixin, generic.ListView):
    model = Appointment
    template_name = 'pets/appt_list.html'
    paginate_by = 18  # opcional

    def get_queryset(self):
        user = self.request.user
        qs = Appointment.objects.select_related('pet').filter(
            Q(pet__owner=user) | Q(pet__groups__members=user)
        ).distinct()

        q = self.request.GET.get('q') or ''
        status = self.request.GET.get('status') or ''
        pet_id = self.request.GET.get('pet') or ''
        show_done = self.request.GET.get('show_done')  # "1" o None

        if q:
            qs = qs.filter(
                Q(reason__icontains=q) |
                Q(place__icontains=q) |
                Q(notes__icontains=q) |
                Q(pet__name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        if pet_id:
            qs = qs.filter(pet_id=pet_id)
        if not show_done:
            qs = qs.exclude(status='done')  # por defecto ocultar realizadas (como “archivadas”)

        return qs.order_by('-datetime')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        ctx['q'] = self.request.GET.get('q', '')
        ctx['status_val'] = self.request.GET.get('status', '')
        ctx['pet_val'] = self.request.GET.get('pet', '')
        ctx['show_done'] = self.request.GET.get('show_done') == '1'
        ctx['pets_for_filter'] = Pet.objects.filter(
            Q(owner=user) | Q(groups__members=user)
        ).distinct().order_by('name')
        return ctx


# --- CREAR ---
class AppointmentCreateView(LoginRequiredMixin, generic.CreateView):
    model = Appointment
    form_class = AppointmentForm
    template_name = 'pets/appt_form.html'
    success_url = reverse_lazy('pets:appt_list')

    def get_initial(self):
        initial = super().get_initial()
        if pet_id := self.request.GET.get('pet'):
            initial['pet'] = pet_id
        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        user = self.request.user
        form.fields['pet'].queryset = Pet.objects.filter(
            Q(owner=user) | Q(groups__members=user)
        ).distinct()
        form.fields['related_treatment'].queryset = Treatment.objects.filter(
            pet__in=form.fields['pet'].queryset
        ).distinct()
        return form

    def form_valid(self, form):
        messages.success(self.request, "Cita creada con éxito.")
        return super().form_valid(form)


class AppointmentUpdateView(LoginRequiredMixin, generic.UpdateView):
    model = Appointment
    form_class = AppointmentForm
    template_name = 'pets/appt_form.html'
    success_url = reverse_lazy('pets:appt_list')

    def get_queryset(self):
        user = self.request.user
        return Appointment.objects.filter(
            Q(pet__owner=user) | Q(pet__groups__members=user)
        ).distinct()

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        user = self.request.user
        form.fields['pet'].queryset = Pet.objects.filter(
            Q(owner=user) | Q(groups__members=user)
        ).distinct()
        form.fields['related_treatment'].queryset = Treatment.objects.filter(
            pet__in=form.fields['pet'].queryset
        ).distinct()
        return form

    def form_valid(self, form):
        messages.success(self.request, "Cita actualizada.")
        return super().form_valid(form)

class AppointmentDetailView(LoginRequiredMixin, generic.DetailView):
    model = Appointment
    template_name = 'pets/appt_detail.html'

    # (opcional) reforzar permisos de acceso
    def get_queryset(self):
        user = self.request.user
        return Appointment.objects.select_related('pet').filter(
            Q(pet__owner=user) | Q(pet__groups__members=user)
        ).distinct()

