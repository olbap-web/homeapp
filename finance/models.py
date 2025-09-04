# finance/models.py
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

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
    descripcion = models.CharField(max_length=60, unique=True)
    class Meta:
        ordering = ["descripcion"]
    def __str__(self) -> str:
        return self.descripcion

class Categoria(TimeStampedModel):
    descripcion = models.CharField(max_length=80, unique=True)
    class Meta:
        ordering = ["descripcion"]
    def __str__(self) -> str:
        return self.descripcion

class Gasto(TimeStampedModel):
    ESTADO_PAGO = (
        ("pendiente", "Pendiente"),
        ("parcial",   "Parcial"),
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

    class Meta:
        indexes = [
            models.Index(fields=["anio", "mes"]),
            models.Index(fields=["categoria", "anio", "mes"]),
            models.Index(fields=["metodo", "anio", "mes"]),
            models.Index(fields=["estado_pago"]),
        ]
        ordering = ["-anio", "-mes", "-created_at"]

    def __str__(self) -> str:
        return f"{self.concepto} · {self.monto} · {self.mes:02d}/{self.anio}"
