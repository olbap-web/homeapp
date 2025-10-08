from django.urls import path
from .views import (
    NoteListView, NoteDetailView, NoteCreateView, NoteUpdateView,
    NotePinToggleView, NoteArchiveToggleView,
    DashboardPinnedNotesWidgetView,
)

app_name = "pbl_notes"

urlpatterns = [
    path("", NoteListView.as_view(), name="note_list"),
    path("create/", NoteCreateView.as_view(), name="note_create"),
    path("<int:pk>/", NoteDetailView.as_view(), name="note_detail"),
    path("<int:pk>/edit/", NoteUpdateView.as_view(), name="note_update"),
    path("<int:pk>/pin-toggle/", NotePinToggleView.as_view(), name="note_pin_toggle"),
    path("<int:pk>/archive-toggle/", NoteArchiveToggleView.as_view(), name="note_archive_toggle"),

    # widget dashboard (inclúyelo desde tu dashboard)
    path("dashboard/widget/pinned/", DashboardPinnedNotesWidgetView.as_view(), name="dashboard_widget_pinned"),
]
