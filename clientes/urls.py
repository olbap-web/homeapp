from django.urls import path
from . import views

app_name = "clientes"

urlpatterns = [
    path('registro/', views.registro_cliente_view, name='registro'),
    # path('<int:anio>/<int:mes>/', views.vista_calendario, name='calendario_mes'),
    
    # path('tarea/crear/', views.crear_tarea, name='crear_tarea'),
    # path('tarea/<int:tarea_id>/detalle/', views.detalle_tarea_api, name='detalle_tarea_api'),
    # path('tarea/<int:tarea_id>/editar/', views.editar_tarea, name='editar_tarea'),
    # path('tarea/<int:tarea_id>/toggle/', views.alternar_estado_tarea, name='toggle_tarea'),
    
    # path('tarea/<int:tarea_id>/comentar/', views.agregar_comentario, name='agregar_comentario'),
    # path('comentario/<int:comentario_id>/editar/', views.editar_comentario, name='editar_comentario'),
    # path('comentario/<int:comentario_id>/eliminar/', views.eliminar_comentario, name='eliminar_comentario'),
]
