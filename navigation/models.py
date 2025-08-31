from django.db import models

# Create your models here.

from django.db import models
from django.contrib.auth.models import Group, Permission

class Menu(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)

    def __str__(self):
        return self.name

class MenuItem(models.Model):
    class Visibility(models.TextChoices):
        PUBLIC = "PUBLIC", "Público (sin login)"
        AUTHENTICATED = "AUTH", "Solo autenticados"
        BOTH = "BOTH", "Ambos (público y autenticado)"  # útil si cambia el destino

    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name="items")
    parent = models.ForeignKey('self', null=True, blank=True,
                               on_delete=models.CASCADE, related_name='children')
    title = models.CharField(max_length=100)
    # Dos opciones de destino: por nombre de URL interna o URL externa
    url_name = models.CharField(max_length=100, blank=True, help_text="Nombre de URL de Django (opcional)")
    external_url = models.URLField(blank=True)
    icon = models.CharField(max_length=50, blank=True)  # si usas iconos (Bootstrap/Lucide)
    order = models.PositiveIntegerField(default=0)

    visibility = models.CharField(max_length=6, choices=Visibility.choices, default=Visibility.PUBLIC)

    # Acceso fino: por rol (Group) y/o permisos
    groups = models.ManyToManyField(Group, blank=True)
    permissions = models.ManyToManyField(Permission, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['menu', 'parent__id', 'order', 'id']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse, NoReverseMatch
        if self.url_name:
            try:
                return reverse(self.url_name)
            except NoReverseMatch:
                return "#"
        return self.external_url or "#"
