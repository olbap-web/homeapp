from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Project, Feature, FeatureComment, ProjectCharge

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    # Columnas que se mostrarán en el listado principal
    list_display = ('title', 'owner', 'client_name', 'status', 'deadline', 'created_at')
    
    # Filtros laterales para segmentar rápidamente
    list_filter = ('status', 'owner', 'created_at')
    
    # Buscador por texto (útil cuando tengas muchos proyectos o clientes)
    search_fields = ('title', 'client_name', 'owner__username', 'owner__email')
    
    # Orden por defecto (los más nuevos primero)
    ordering = ('-created_at',)


@admin.register(Feature)
class FeatureAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'priority', 'is_completed')
    list_filter = ('is_completed', 'priority', 'project__title')
    search_fields = ('title', 'description', 'project__title')


@admin.register(FeatureComment)
class FeatureCommentAdmin(admin.ModelAdmin):
    list_display = ('feature', 'created_at')
    list_filter = ('created_at', 'feature__project__title')
    search_fields = ('comment', 'feature__title')


@admin.register(ProjectCharge)
class ProjectChargeAdmin(admin.ModelAdmin):
    list_display = ('concept', 'project', 'amount', 'due_date', 'charge_type', 'is_paid')
    list_filter = ('is_paid', 'charge_type', 'is_recurrent', 'due_date')
    search_fields = ('concept', 'project__title')
    ordering = ('due_date',)