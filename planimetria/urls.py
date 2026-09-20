from django.urls import path
from . import views

app_name = 'planimetria'

urlpatterns = [
    path('', views.PlanoListView.as_view(), name='list'),
    path('crear/', views.PlanoCreateView.as_view(), name='create'),
    path('<int:pk>/editar/', views.PlanoUpdateView.as_view(), name='update'),
    path('<int:pk>/eliminar/', views.PlanoDeleteView.as_view(), name='delete'),
    path('<int:pk>/editor/', views.PlanoEditorView.as_view(), name='editor'),
]