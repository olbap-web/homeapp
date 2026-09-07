from django.urls import path
from . import views

app_name = "cloudflare"

urlpatterns = [
    path('', views.dashboard_cloudflare_view, name='dashboard'),
    
    path('buscar/', views.buscar_dominios_view, name='buscar_dominio'),
    
    path('dominio/<str:zone_id>/', views.configuracion_dominio_view, name='configurar_dominio'),
    
    path('dominio/<str:zone_id>/registro/<str:record_id>/eliminar/', views.eliminar_registro_view, name='eliminar_registro'),
]