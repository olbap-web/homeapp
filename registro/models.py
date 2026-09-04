from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from django.db.models import Count

class Plantilla(models.Model):
    nombre = models.CharField(max_length=255, unique=True, verbose_name="Nombre del Paso (Ej: Prop. Perfiles)")
    is_active = models.BooleanField(default=True, verbose_name="¿Está Activo?")
    orden = models.PositiveIntegerField(default=0, help_text="Para mantener el mismo orden del Excel")
    
    def __str__(self):
        return self.nombre
    
    class Meta:
        db_table = "reg_plantilla"
        ordering = ["orden"]


class Linea(models.Model):
    nombre = models.CharField(max_length=255, unique=True, verbose_name="Nombre del Paso (Ej: Prop. Perfiles)")
    is_active = models.BooleanField(default=True, verbose_name="¿Está Activo?")
    # orden = models.PositiveIntegerField(default=0, help_text="Para mantener el mismo orden del Excel")
    
    def __str__(self):
        return self.nombre
    
    class Meta:
        db_table = "reg_linea"


class Registro(models.Model):
    ESTADO_GLOBAL = (
        ("incorporado", "Incorporado"),
        ("pendiente", "Pendiente"),
        ("pendiente_revision", "Pendiente Revisión"),
        ("revisado", "Revisado"),
        ("sin_iniciar", "Sin Iniciar"),
        ("pendiente_corr_SAP", "Pendiente Corrección SAP"),
        ("en_proceso", "En Proceso"),
    )
    
    codigo = models.CharField(max_length=255, null=False, blank=False, verbose_name="Codigo Ventana")
    # linea = models.CharField(max_length=255, null=False, blank=False, verbose_name="Linea")
    linea = models.ForeignKey(Linea, on_delete=models.PROTECT, default=1, null=True, blank=True)
    estado = models.CharField(max_length=50, choices=ESTADO_GLOBAL, default="sin_iniciar", db_index=True)
    observacion = models.TextField(verbose_name="Observación", null=True, blank=True)
    
    def __str__(self):
        return f"{self.codigo} - {self.linea} [{self.estado}]"
    
    # Cálculo dinámico del porcentaje de avance
    @property
    def porcentaje_avance(self):
        total_parametros = self.parametros.count()
        if total_parametros == 0:
            return 0.0
            
        parametros_listos = self.parametros.filter(estado="listo").count()
        avance = (parametros_listos / total_parametros) * 100
        return round(avance, 2)
    
    class Meta:
        db_table = "reg_registro"


class Parametro(models.Model):
    ESTADO_PARAMETRO = (
        ("en_proceso", "En Proceso"),
        ("listo", "Listo"),
        ("pendiente", "Pendiente"),
        ("sin_iniciar", "Sin Iniciar"),
    )
    
    registro = models.ForeignKey(Registro, on_delete=models.CASCADE, related_name="parametros")
    plantilla = models.ForeignKey(Plantilla, on_delete=models.PROTECT)
    estado = models.CharField(max_length=50, choices=ESTADO_PARAMETRO, default="sin_iniciar", db_index=True)
    
    def __str__(self):
        return f"{self.plantilla.nombre} - {self.estado}"
    
    class Meta:
        db_table = "reg_registro_parametro"
        ordering=["plantilla__orden"]


@receiver(post_save, sender=Registro)
def generar_parametros_automaticos(sender, instance, created, **kwargs):
    if created:  # Solo se ejecuta al crear (INSERT)
        plantillas_activas = Plantilla.objects.filter(is_active=True)
        
        # Usamos bulk_create para hacer un solo query a la BD
        parametros_nuevos = [
            Parametro(registro=instance, plantilla=plantilla, estado="sin_iniciar")
            for plantilla in plantillas_activas
        ]
        
        Parametro.objects.bulk_create(parametros_nuevos)