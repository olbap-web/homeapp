from django.urls import path
from . import views

app_name = "digital"

urlpatterns = [
    # Vista principal (Listado de Droplets)
    path('', views.lista_droplets_view, name='lista_droplets'),
    path('crear/', views.crear_servidor_view, name='crear_servidor'),
    
    path('<int:droplet_id>/', views.droplet_detalle_view, name='droplet_detalle'),
    path('<int:droplet_id>/snapshot/', views.crear_snapshot_view, name='crear_snapshot'),
    
    # Nueva ruta para destruir el servidor
    path('<int:droplet_id>/eliminar/', views.eliminar_servidor_view, name='eliminar_servidor'),
    path('factura/<str:invoice_id>/descargar/', views.descargar_factura_pdf_view, name='descargar_factura'),
]