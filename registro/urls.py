from django.urls import path
from . import views

app_name = "registro"

urlpatterns = [
    path('tablero/', views.tablero_registros, name='tablero_registros'),
    path('api/actualizar-parametro/', views.actualizar_parametro, name='actualizar_parametro'),
    path('plantillas/', views.gestionar_plantillas, name='gestionar_plantillas'),
    path('crear/', views.crear_registro, name='crear_registro'),
    
    path('sincronizar/<int:registro_id>/', views.sincronizar_parametros, name='sincronizar_parametros'),
    path('editar/<int:registro_id>/', views.editar_registro, name='editar_registro'),
    
    path('plantillas/editar/<int:plantilla_id>/', views.editar_plantilla, name='editar_plantilla'),
    
    # ... tus rutas anteriores ...
    path('lineas/', views.gestionar_lineas, name='gestionar_lineas'),
    path('lineas/editar/<int:linea_id>/', views.editar_linea, name='editar_linea'),
    path('estadisticas/', views.estadisticas_registros, name='estadisticas_registros'),
    
]

