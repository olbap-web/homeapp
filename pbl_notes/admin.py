from django.contrib import admin

# Register your models here.
from .models import Note

@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "owner", "is_pinned", "is_archived", "updated_at")
    list_filter  = ("is_pinned", "is_archived")
    search_fields = ("title", "content")
    autocomplete_fields = ("owner",)
