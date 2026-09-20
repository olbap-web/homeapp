from django.urls import path
from . import views

app_name = 'diagramas'

urlpatterns = [
    path('', views.lista_diagramas, name='list'),
    path('crear/', views.crear_diagrama, name='crear_diagrama'),
    path('<int:pk>/eliminar/', views.eliminar_diagrama, name='eliminar_diagrama'),
    path('<int:pk>/editor/', views.editar_diagrama, name='editar_diagrama'),
    path('<int:pk>/guardar/', views.guardar_diagrama, name='guardar_diagrama'),
]