from django.urls import path
from . import views

app_name = "gastos"
urlpatterns = [
    path("", views.GastoListView.as_view(), name="list"),
    path("nuevo/", views.GastoCreateView.as_view(), name="create"),
    path("<int:pk>/editar/", views.GastoUpdateView.as_view(), name="edit"),
    path("<int:pk>/eliminar/", views.GastoDeleteView.as_view(), name="delete"),
    path('ahorros/', views.AhorroListView.as_view(), name='ahorro_list'),
    path("plantillas/", views.PlantillaGastoListView.as_view(), name="plantilla_list"),
    path("plantillas/nuevo/", views.PlantillaCreateView.as_view(), name="plantilla_create"),
    path("plantillas/<int:pk>/editar/", views.PlantillaUpdateView.as_view(), name="plantilla_edit"),
    path("plantillas/generar/", views.GenerarGastosDesdePlantillaView.as_view(), name="generar_desde_plantilla"),
    
    # path("dashboard/", views.DashboardAnualView.as_view(), name="dashboard_anual"),
    path("dashboard/", views.DashboardAnualConsolidadoView.as_view(), name="dashboard_anual_consolidado"),
    path('gastos/marcar-pagados/', views.MarcarComoPagadoBulkView.as_view(), name='marcar_pagados_bulk'),
    
    
]
