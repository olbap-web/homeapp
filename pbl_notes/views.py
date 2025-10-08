from django.shortcuts import render

# Create your views here.
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.urls import reverse, reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View, TemplateView

from .forms import NoteForm
from .models import Note

# Listado: solo mis notas (con búsqueda y ver archivadas)
class NoteListView(LoginRequiredMixin, ListView):
    model = Note
    template_name = "pbl_notes/note_list.html"
    paginate_by = 12

    def get_queryset(self):
        user = self.request.user
        q = (self.request.GET.get("q") or "").strip()
        show_archived = self.request.GET.get("archived") == "1"
        only_pinned = self.request.GET.get("solo_ancladas") == "1"

        qs = Note.objects.filter(owner=user)
        if not show_archived:
            qs = qs.filter(is_archived=False)
        if only_pinned:
            qs = qs.filter(is_pinned=True)
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(content__icontains=q))

        return qs.select_related("owner")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["q"] = (self.request.GET.get("q") or "").strip()
        ctx["show_archived"] = self.request.GET.get("archived") == "1"
        ctx["only_pinned"] = self.request.GET.get("solo_ancladas") == "1"
        return ctx


class NoteDetailView(LoginRequiredMixin, DetailView):
    model = Note
    template_name = "pbl_notes/note_detail.html"

    def get_queryset(self):
        return Note.objects.filter(owner=self.request.user).select_related("owner")


class NoteCreateView(LoginRequiredMixin, CreateView):
    model = Note
    form_class = NoteForm
    template_name = "pbl_notes/note_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class NoteUpdateView(LoginRequiredMixin, UpdateView):
    model = Note
    form_class = NoteForm
    template_name = "pbl_notes/note_form.html"

    def get_queryset(self):
        return Note.objects.filter(owner=self.request.user)


class NotePinToggleView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        note = Note.objects.filter(pk=kwargs["pk"], owner=request.user).first()
        if note:
            note.unpin() if note.is_pinned else note.pin()
            return HttpResponseRedirect(reverse("pbl_notes:note_detail", args=[note.pk]))
        return HttpResponseRedirect(reverse("pbl_notes:note_list"))


class NoteArchiveToggleView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        note = Note.objects.filter(pk=kwargs["pk"], owner=request.user).first()
        if note:
            note.unarchive() if note.is_archived else note.archive()
            return HttpResponseRedirect(reverse("pbl_notes:note_detail", args=[note.pk]))
        return HttpResponseRedirect(reverse("pbl_notes:note_list"))


# Widget para el dashboard: SOLO notas ancladas, no archivadas
class DashboardPinnedNotesWidgetView(LoginRequiredMixin, TemplateView):
    template_name = "pbl_notes/_dashboard_pinned_notes.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["pinned_notes"] = (Note.objects
                               .filter(owner=self.request.user, is_pinned=True, is_archived=False)
                               .order_by("-updated_at")[:8])
        return ctx
