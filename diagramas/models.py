from django.db import models

# Create your models here.

from projects.models import TimeStampedModel, Project

class Diagrama(TimeStampedModel):
    
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True, null=True)
    contenido_json = models.JSONField(default=dict, blank=True)
    # project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='proyectos')
    # creado_el = models.DateTimeField(auto_now_add=True)
    # actualizado_el = models.DateTimeField(auto_now=True)

    class Meta:
        db_table="diag_ diagrama"

    def __str__(self):
        return self.nombre