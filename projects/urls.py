from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('dashboard/', views.projects_dashboard, name='dashboard'),
    path('create/', views.ProjectCreateView.as_view(), name='project_create'),
    path('<int:project_id>/feature/add/', views.FeatureCreateView.as_view(), name='feature_create'),
    path('feature/<int:feature_id>/toggle/', views.toggle_feature_status, name='feature_toggle'),
    path('<int:project_id>/charge/add/', views.ProjectChargeCreateView.as_view(), name='charge_create'),
    path('project/<int:pk>/update/', views.ProjectUpdateView.as_view(), name='project_update'),
    path('charge/<int:charge_id>/toggle-paid/', views.toggle_charge_paid, name='charge_toggle_paid'),
    path('charge/<int:pk>/update/', views.ProjectChargeUpdateView.as_view(), name='charge_update'),
    path('feature/<int:pk>/update/', views.FeatureUpdateView.as_view(), name='feature_update'),
    path('sprints/', views.sprint_dashboard, name='sprint_dashboard'),

    path("sprints/exportar/", views.export_sprint_excel, name="sprint_export_excel"),


]