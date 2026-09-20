from django.db import models

from finance.models import TimeStampedModel

from families.models import FamilyGroup

# Create your models here.

class Plano(TimeStampedModel):
    nombre = models.CharField(max_length=200, null=False, blank=False)
    descripcion = models.TextField(verbose_name="Descripcion", null=True,)
    family_group = models.ForeignKey(FamilyGroup, on_delete=models.CASCADE, related_name='planos')
    escala_px_por_metro = models.FloatField(default=50.0) 
    datos_graficos = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table="plan_plano"


    def __str__(self):
        return f"{self.nombre} ({self.family_group.name})"

