from django.contrib import admin

# Register your models here.
from .models import Tarea, TipoTarea, ComentarioTarea

admin.site.register(Tarea)
admin.site.register(TipoTarea)
admin.site.register(ComentarioTarea)
