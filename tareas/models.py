from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class TipoTarea(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    color = models.CharField(
        max_length=7, 
        default='#0d6efd', 
        help_text='Código de color Hexadecimal (ej: #fd7e14 para naranjo, #0d6efd para azul)'
    )

    class Meta:
        verbose_name = "Tipo de Tarea"
        verbose_name_plural = "Tipos de Tareas"
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Tarea(models.Model):
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    fecha = models.DateField(default=timezone.now)
    completada = models.BooleanField(default=False)
    
    # Tipo de tarea con su respectivo color
    tipo = models.ForeignKey(
        TipoTarea,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tareas'
    )
    
    # Creador de la tarea
    creador = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='tareas_creadas'
    )
    
    # Usuarios asignados
    asignados = models.ManyToManyField(
        User, 
        related_name='tareas_asignadas',
        blank=True
    )
    
    # Seguimiento de finalización
    completada_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tareas_completadas'
    )
    completada_en = models.DateTimeField(null=True, blank=True)

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['completada', 'creado_en']

    def __str__(self):
        estado = f"✓ por {self.completada_por.username}" if self.completada else "✗"
        tipo_str = f"[{self.tipo.nombre}] " if self.tipo else ""
        return f"{tipo_str}{self.titulo} - {self.fecha} ({estado})"

class ComentarioTarea(models.Model):
    tarea = models.ForeignKey(Tarea, on_delete=models.CASCADE, related_name='comentarios')
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    texto = models.TextField()
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['creado_en']

    def __str__(self):
        return f"Comentario de {self.usuario.username} en '{self.tarea.titulo}'"
