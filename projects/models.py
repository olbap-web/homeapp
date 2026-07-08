from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User

# from ..finance.models import TimeStampedModel

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True


class Project(TimeStampedModel):
    STATUS_CHOICES = [
        ('planning', 'Planificación'),
        ('active', 'En Desarrollo'),
        ('maintenance', 'Mantenimiento'),
        ('completed', 'Completado'),
    ]
    
    title = models.CharField(max_length=200)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="projects")
    client_name = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')
    deadline = models.DateField(blank=True, null=True)

    def __str__(self):
        return self.title


class Feature(TimeStampedModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='features')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)
    priority = models.IntegerField(default=3) 

    def __str__(self):
        return f"[{self.project.title}] {self.title}"


class FeatureComment(TimeStampedModel):
    """
    Registra el historial de avance, notas u observaciones de una funcionalidad.
    Al heredar de TimeStampedModel, ya incluye creadat_at (con fecha y hora) y updated_at.
    """
    feature = models.ForeignKey(Feature, on_delete=models.CASCADE, related_name='comments')
    comment = models.TextField(verbose_name="Observación / Comentario")

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Nota en {self.feature.title} ({self.created_at.strftime('%d/%m/%Y %H:%M')})"


class ProjectCharge(TimeStampedModel):
    CHARGE_TYPES = [
        ('server', 'Servidor / Hosting'),
        ('domain', 'Dominio'),
        ('development', 'Hito de Desarrollo'),
        ('maintenance', 'Soporte / Mensualidad'),
    ]
    
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='charges')
    concept = models.CharField(max_length=200)
    charge_type = models.CharField(max_length=20, choices=CHARGE_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    is_paid = models.BooleanField(default=False)
    is_recurrent = models.BooleanField(default=False)
    alert_enabled = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.concept} - {self.amount}"