from django.contrib import admin

# Register your models here.
from .models import Session

admin.site.register(Session)



from .models import CVProfile, CVExperience, CVEducation, CVSkill, CVProjectHighlight

# --- INLINES ---

class CVExperienceInline(admin.StackedInline):
    model = CVExperience
    extra = 0  # Cero formularios vacíos por defecto (puedes agregar con el botón '+')
    # Opcional: Agrupar campos para que se vea más ordenado en el admin
    fieldsets = (
        ('Información Principal', {
            'fields': (('job_title', 'company'), 'category')
        }),
        ('Fechas', {
            'fields': (('start_date', 'end_date', 'is_current'), 'time_spent')
        }),
        ('Detalles', {
            'fields': ('description', 'responsibilities')
        }),
    )

class CVEducationInline(admin.TabularInline):
    model = CVEducation
    extra = 1  # Muestra 1 fila vacía lista para llenar
    fields = ('degree', 'institution', 'order')

class CVSkillInline(admin.TabularInline):
    model = CVSkill
    extra = 1
    fields = ('name', 'category', 'is_highlighted', 'order')

class CVProjectHighlightInline(admin.TabularInline):
    model = CVProjectHighlight
    extra = 1
    fields = ('description', 'order')


# --- ADMIN PRINCIPAL ---

@admin.register(CVProfile)
class CVProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'headline', 'email')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'headline')
    
    # Agrupamos los campos del perfil principal para que se vea ordenado
    fieldsets = (
        ('Usuario y Titular', {
            'fields': ('user', 'headline', 'about_me')
        }),
        ('Información de Contacto', {
            'fields': ('email', 'website', 'blog', 'linkedin')
        }),
        ('Textos Adicionales', {
            'fields': ('cloud_devops_description',)
        }),
    )
    
    # Aquí le decimos a Django que inserte los modelos relacionados en la misma página
    inlines = [
        CVExperienceInline,
        CVEducationInline,
        CVProjectHighlightInline,
        CVSkillInline,
    ]