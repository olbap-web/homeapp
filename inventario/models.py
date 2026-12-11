from django.conf import settings
from django.db import models
from families.models import FamilyGroup
from finance.models import Categoria as CategoriaGasto
from finance.models import MetodoPago


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True


class Categoria(TimeStampedModel):
    """Catálogo global de categorías de producto para evitar duplicados."""

    nombre = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "inv_categoria"
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class ProductoTipo(TimeStampedModel):
    """Catálogo global de tipos de producto."""

    nombre = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "inv_tipo_producto"
        verbose_name = "Tipo de producto"
        verbose_name_plural = "Tipos de producto"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Producto(TimeStampedModel):
    """Catálogo global compartido entre todos los grupos familiares."""

    categoria_gasto = models.ForeignKey(
        CategoriaGasto,
        on_delete=models.SET_NULL,
        related_name="productos_inventario",
        verbose_name="Categoría de Gasto",
        null=True,
        blank=True,
    )
    categoria_producto = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        related_name="productos",
        verbose_name="Categoría de Producto",
        null=True,
        blank=True,
    )
    tipo_producto = models.ForeignKey(
        ProductoTipo,
        on_delete=models.SET_NULL,
        related_name="productos",
        verbose_name="Tipo de Producto",
        null=True,
        blank=True,
    )
    nombre = models.CharField(max_length=255)
    monto = models.PositiveBigIntegerField(default=0, verbose_name="Precio referencial")

    class Meta:
        db_table = "inv_producto"
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ["nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["nombre", "tipo_producto"],
                name="uq_inv_producto_nombre_tipo",
            )
        ]

    def __str__(self):
        return f"{self.nombre} (${self.monto:,})"


class Inventario(TimeStampedModel):
    """Stock privado por grupo familiar."""

    family_group = models.ForeignKey(
        FamilyGroup,
        on_delete=models.CASCADE,
        related_name="inventarios",
        verbose_name="Grupo Familiar",
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name="registros_inventario",
        verbose_name="Producto",
    )
    cantidad = models.PositiveIntegerField(default=0, verbose_name="Stock actual")
    stock_minimo = models.PositiveIntegerField(default=0, verbose_name="Stock mínimo")

    class Meta:
        db_table = "inv_inventario"
        verbose_name = "Inventario"
        verbose_name_plural = "Inventarios"
        constraints = [
            models.UniqueConstraint(
                fields=["family_group", "producto"],
                name="uq_inv_inventario_grupo_producto",
            )
        ]

    def __str__(self):
        return f"[{self.family_group}] {self.producto.nombre}: {self.cantidad} un."

    @property
    def bajo_stock(self):
        return self.cantidad <= self.stock_minimo


class MovimientoInventario(TimeStampedModel):
    class TipoMovimiento(models.TextChoices):
        SALIDA = "SALIDA", "Salida / Consumo"
        ENTRADA = "ENTRADA", "Entrada / Compra"
        # AJUSTE = "AJUSTE", "Ajuste manual"

    inventario = models.ForeignKey(
        Inventario,
        on_delete=models.CASCADE,
        related_name="movimientos",
        verbose_name="Inventario",
    )
    tipo = models.CharField(
        max_length=10,
        choices=TipoMovimiento.choices,
        default=TipoMovimiento.ENTRADA,
    )
    cantidad = models.PositiveIntegerField(verbose_name="Cantidad")
    motivo = models.CharField(max_length=255, blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="movimientos_inventario",
    )

    class Meta:
        db_table = "inv_movimiento"
        verbose_name = "Movimiento de inventario"
        verbose_name_plural = "Movimientos de inventario"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_tipo_display()} ({self.cantidad}) - {self.inventario.producto.nombre}"


"""CARRITO / LISTA DE COMPRAS"""


class Carrito(TimeStampedModel):
    """Lista de compras por grupo familiar para planificar qué comprar."""

    class EstadoCarrito(models.TextChoices):
        ACTIVO = "ACTIVO", "En preparación / Compra"
        COMPLETADO = "COMPLETADO", "Compra realizada"
        CANCELADO = "CANCELADO", "Cancelado"

    family_group = models.ForeignKey(
        FamilyGroup,
        on_delete=models.CASCADE,
        related_name="inv_carritos",
        verbose_name="Grupo Familiar",
    )
    nombre = models.CharField(
        max_length=120,
        default="Lista de compras",
        verbose_name="Nombre de la lista",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inv_carritos",
    )
    estado = models.CharField(
        max_length=15,
        choices=EstadoCarrito.choices,
        default=EstadoCarrito.ACTIVO,
    )
    total = models.PositiveBigIntegerField(verbose_name="Total estimado", default=0)
    metodo_pago = models.ForeignKey(
        MetodoPago,
        on_delete=models.SET_NULL,
        related_name="inv_carritos",
        verbose_name="Método de Pago",
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "inv_carrito"
        verbose_name = "Carrito / Lista de compras"
        verbose_name_plural = "Carritos / Listas de compras"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.nombre} ({self.get_estado_display()})"

    def recalcular_total(self):
        total = sum(item.subtotal for item in self.items.all())
        self.total = total
        self.save(update_fields=["total", "updated_at"])
        return total


class CarritoItem(TimeStampedModel):
    carrito = models.ForeignKey(
        Carrito,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Carrito",
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="carrito_items",
        verbose_name="Producto",
    )
    cantidad = models.PositiveIntegerField(default=1, verbose_name="Cantidad a comprar")
    precio_unitario = models.PositiveBigIntegerField(verbose_name="Precio unitario")
    comprado = models.BooleanField(default=False, verbose_name="Marcado en compra")

    class Meta:
        db_table = "inv_carrito_item"
        verbose_name = "Ítem de lista de compras"
        verbose_name_plural = "Ítems de lista de compras"
        constraints = [
            models.UniqueConstraint(
                fields=["carrito", "producto"],
                name="uq_inv_carrito_item_producto",
            )
        ]

    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre}"

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario