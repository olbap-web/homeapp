# finance/models.py
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

from families.models import FamilyGroup

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True

class GastoTipo(TimeStampedModel):
    descripcion = models.CharField(max_length=50, unique=True)
    class Meta:
        verbose_name = "Tipo de movimiento"
        verbose_name_plural = "Tipos de movimiento"
        ordering = ["descripcion"]
    def __str__(self) -> str:
        return self.descripcion

class MetodoPago(TimeStampedModel):
    # Opcional: Quitamos unique=True de descripcion para que distintas familias 
    # puedan tener un método con el mismo nombre (ej. "Efectivo" o "Banco Falabella")
    descripcion = models.CharField(max_length=60)
    
    # NUEVO CAMPO MULTI-TENANT:
    family_group = models.ForeignKey(
        FamilyGroup,
        on_delete=models.CASCADE,
        related_name="metodos_pago",
        verbose_name="Grupo Familiar",
        null=True,
        blank=True
    )

    class Meta:
        ordering = ["descripcion"]
        # Evita duplicar el mismo nombre de método dentro de UN MISMO grupo familiar
        unique_together = ("descripcion", "family_group")

    def __str__(self) -> str:
        return f" {self.descripcion} - {self.family_group}"

class Categoria(TimeStampedModel):
    descripcion = models.CharField(max_length=80, unique=True)
    class Meta:
        ordering = ["descripcion"]
    def __str__(self) -> str:
        return self.descripcion

class Gasto(TimeStampedModel):
    ESTADO_PAGO = (
        ("pendiente", "Pendiente"),
        # ("parcial",   "Parcial"),
        ("pagado",    "Pagado"),
    )

    id = models.BigAutoField(primary_key=True)

    tipo = models.ForeignKey(GastoTipo, on_delete=models.PROTECT, related_name="movimientos")
    metodo = models.ForeignKey(MetodoPago, on_delete=models.PROTECT, related_name="movimientos")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="movimientos")

    concepto = models.CharField(max_length=120)

    # CAMBIADO: a entero. Si quieres IntegerField normal, reemplaza por IntegerField.
    monto = models.BigIntegerField(validators=[MinValueValidator(0)])

    mes  = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    anio = models.PositiveSmallIntegerField(validators=[MinValueValidator(1900), MaxValueValidator(3000)])

    estado_pago = models.CharField(max_length=10, choices=ESTADO_PAGO, default="pendiente", db_index=True)

    family_group = models.ForeignKey(
        FamilyGroup,
        on_delete=models.CASCADE,
        related_name="gastos",
        verbose_name="Grupo Familiar",
        null=True,  # Permitimos null temporalmente para la migración
        blank=True
    )
    
    
    class Meta:
        indexes = [
            models.Index(fields=["family_group", "anio", "mes"]),
            models.Index(fields=["anio", "mes"]),
            models.Index(fields=["categoria", "anio", "mes"]),
            models.Index(fields=["metodo", "anio", "mes"]),
            models.Index(fields=["estado_pago"]),
        ]
        ordering = ["-anio", "-mes", "-created_at"]

    def __str__(self) -> str:
        return f"{self.concepto} · {self.monto} · {self.mes:02d}/{self.anio}"



#### NUEVO
class PlantillaGasto(TimeStampedModel):
    """
    Representa la definición de un gasto o ingreso recurrente.
    """
    descripcion = models.CharField(max_length=120)
    
    tipo = models.ForeignKey(GastoTipo, on_delete=models.PROTECT, related_name="plantillas")
    metodo = models.ForeignKey(MetodoPago, on_delete=models.PROTECT, related_name="plantillas")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="plantillas")
    
    monto_estimado = models.BigIntegerField(validators=[MinValueValidator(0)])
    dia_sugerido = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(31)],
        help_text="Día del mes en que suele ocurrir el movimiento",
        default=1
    )
    
    activo = models.BooleanField(default=True, help_text="Si está desactivado, no se generará en el mes.")
    family_group = models.ForeignKey(
        FamilyGroup,
        on_delete=models.CASCADE,
        related_name="plantillas_gasto",
        verbose_name="Grupo Familiar",
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = "Plantilla de Gasto"
        verbose_name_plural = "Plantillas de Gastos"
        ordering = ["dia_sugerido", "descripcion"]

    def __str__(self) -> str:
        return f"Plantilla: {self.descripcion} ({self.tipo})"