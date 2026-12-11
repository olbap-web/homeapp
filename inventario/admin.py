from django.contrib import admin

# Register your models here.

from .models import (
    Carrito,
    CarritoItem,
    Categoria,
    Inventario,
    MovimientoInventario,
    Producto,
    ProductoTipo,
)


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "is_active", "created_at", "updated_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("nombre",)
    ordering = ("nombre",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(ProductoTipo)
class ProductoTipoAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "is_active", "created_at", "updated_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("nombre",)
    ordering = ("nombre",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nombre",
        "categoria_producto",
        "tipo_producto",
        "categoria_gasto",
        "monto",
        "is_active",
        "created_at",
    )
    list_filter = (
        "is_active",
        "categoria_producto",
        "tipo_producto",
        "categoria_gasto",
        "created_at",
    )
    search_fields = (
        "nombre",
        "categoria_producto__nombre",
        "tipo_producto__nombre",
    )
    list_select_related = ("categoria_producto", "tipo_producto", "categoria_gasto")
    ordering = ("nombre",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Inventario)
class InventarioAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "family_group",
        "producto",
        "cantidad",
        "stock_minimo",
        "estado_bajo_stock",
        "is_active",
        "updated_at",
    )
    list_filter = (
        "is_active",
        "family_group",
        "producto__categoria_producto",
        "producto__tipo_producto",
    )
    search_fields = (
        "producto__nombre",
        "family_group__name",
    )
    list_select_related = (
        "family_group",
        "producto",
        "producto__categoria_producto",
        "producto__tipo_producto",
    )
    list_editable = ("cantidad", "stock_minimo", "is_active")
    ordering = ("family_group", "producto__nombre")
    readonly_fields = ("created_at", "updated_at")

    @admin.display(boolean=True, description="Bajo stock")
    def estado_bajo_stock(self, obj):
        return obj.bajo_stock


@admin.register(MovimientoInventario)
class MovimientoInventarioAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "inventario",
        "family_group_col",
        "tipo",
        "cantidad",
        "motivo",
        "usuario",
        "is_active",
        "created_at",
    )
    list_filter = (
        "tipo",
        "is_active",
        "inventario__family_group",
        "inventario__producto__categoria_producto",
        "created_at",
    )
    search_fields = (
        "inventario__producto__nombre",
        "inventario__family_group__name",
        "motivo",
        "usuario__username",
        "usuario__email",
    )
    list_select_related = (
        "inventario",
        "inventario__family_group",
        "inventario__producto",
        "usuario",
    )
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description="Grupo Familiar", ordering="inventario__family_group")
    def family_group_col(self, obj):
        return obj.inventario.family_group


class CarritoItemInline(admin.TabularInline):
    model = CarritoItem
    extra = 0
    fields = ("producto", "cantidad", "precio_unitario", "comprado", "is_active")
    raw_id_fields = ("producto",)


@admin.register(Carrito)
class CarritoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nombre",
        "family_group",
        "usuario",
        "estado",
        "total",
        "metodo_pago",
        "is_active",
        "created_at",
    )
    list_filter = (
        "estado",
        "is_active",
        "family_group",
        "metodo_pago",
        "created_at",
    )
    search_fields = (
        "nombre",
        "family_group__name",
        "usuario__username",
        "usuario__email",
    )
    list_select_related = ("family_group", "usuario", "metodo_pago")
    inlines = (CarritoItemInline,)
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(CarritoItem)
class CarritoItemAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "carrito",
        "producto",
        "cantidad",
        "precio_unitario",
        "subtotal_col",
        "comprado",
        "is_active",
    )
    list_filter = (
        "comprado",
        "is_active",
        "carrito__estado",
        "carrito__family_group",
        "producto__categoria_producto",
    )
    search_fields = (
        "producto__nombre",
        "carrito__nombre",
        "carrito__family_group__name",
    )
    list_select_related = (
        "carrito",
        "carrito__family_group",
        "producto",
    )
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description="Subtotal")
    def subtotal_col(self, obj):
        return obj.subtotal