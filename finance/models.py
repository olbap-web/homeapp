from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True

class GastoTipo(TimeStampedModel):
    # ejemplos: "ingreso", "egreso"
    descripcion = models.CharField(max_length=50, unique=True)

    class Meta:
        verbose_name = "Tipo de movimiento"
        verbose_name_plural = "Tipos de movimiento"
        ordering = ["descripcion"]

    def __str__(self) -> str:
        return self.descripcion

class MetodoPago(TimeStampedModel):
    # ejemplos: "efectivo", "tarjeta", "transferencia"
    descripcion = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["descripcion"]

    def __str__(self) -> str:
        return self.descripcion

class Categoria(TimeStampedModel):
    # ejemplos: "gasto hogar", "tarjeta", "salud", etc.
    descripcion = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["descripcion"]

    def __str__(self) -> str:
        return self.descripcion

class Gasto(TimeStampedModel):
    # PK grande por si crece el volumen
    id = models.BigAutoField(primary_key=True)

    tipo = models.ForeignKey(GastoTipo, on_delete=models.PROTECT, related_name="movimientos")
    metodo = models.ForeignKey(MetodoPago, on_delete=models.PROTECT, related_name="movimientos")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="movimientos")

    concepto = models.CharField(max_length=120)
    # Usar Decimal para dinero (mejor que INT); si prefieres INT, cambia a IntegerField
    monto = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    mes  = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    anio = models.PositiveSmallIntegerField(validators=[MinValueValidator(1900), MaxValueValidator(3000)])

    class Meta:
        indexes = [
            models.Index(fields=["anio", "mes"]),
            models.Index(fields=["categoria", "anio", "mes"]),
            models.Index(fields=["metodo", "anio", "mes"]),
        ]
        ordering = ["-anio", "-mes", "-created_at"]

    def __str__(self) -> str:
        return f"{self.concepto} · {self.monto} · {self.mes:02d}/{self.anio}"
