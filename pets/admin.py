from django.contrib import admin
from .models import Pet, PetGroup, Medication, Treatment, TreatmentMedication, Appointment, Attachment

class TreatmentMedicationInline(admin.TabularInline):
    model = TreatmentMedication
    extra = 1

class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 1

# NUEVO: inline para la relación through
class PetGroupInline(admin.TabularInline):
    model = PetGroup
    extra = 1
    autocomplete_fields = ('group', 'added_by')  # opcional

@admin.register(Pet)
class PetAdmin(admin.ModelAdmin):
    list_display = ('name', 'species', 'owner', 'microchip')
    search_fields = ('name', 'breed', 'microchip', 'owner__username')
    # QUITAR: filter_horizontal = ('groups',)
    inlines = [PetGroupInline]  # usar inline en su lugar

@admin.register(Treatment)
class TreatmentAdmin(admin.ModelAdmin):
    list_display = ('pet', 'diagnosis', 'status', 'start_date', 'end_date')
    list_filter = ('status', 'start_date')
    search_fields = ('start_Date','created_at','pet__name')
    inlines = [TreatmentMedicationInline, AttachmentInline]

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('pet', 'datetime', 'reason', 'status', 'place', 'attended_by')
    list_filter = ('status', 'datetime')
    autocomplete_fields = ('related_treatment',)

admin.site.register(Medication)
admin.site.register(PetGroup)
admin.site.register(Attachment)
