from django.contrib import admin
from .models import GastoTipo, MetodoPago, Categoria, Gasto

@admin.register(GastoTipo)
class GastoTipoAdmin(admin.ModelAdmin):
    list_display = ("descripcion", "created_at")
    search_fields = ("descripcion",)

@admin.register(MetodoPago)
class MetodoPagoAdmin(admin.ModelAdmin):
    list_display = ("descripcion", "created_at", "family_group")
    search_fields = ("descripcion",)

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("descripcion", "created_at")
    search_fields = ("descripcion",)

@admin.register(Gasto)
class GastoAdmin(admin.ModelAdmin):
    list_display = ("concepto", "monto", "tipo", "categoria", "metodo", "mes", "anio", "created_at", "family_group")
    list_filter = ("tipo", "categoria", "metodo", "anio", "mes")
    search_fields = ("concepto",)
    autocomplete_fields = ("tipo", "categoria", "metodo")
