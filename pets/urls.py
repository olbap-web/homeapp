from django.urls import path
from . import views

app_name = 'pets'

urlpatterns = [
    path('', views.PetListView.as_view(), name='pet_list'),
    path('new/', views.PetCreateView.as_view(), name='pet_create'),
    path('<int:pk>/', views.PetDetailView.as_view(), name='pet_detail'),

    path('treatments/new/', views.treatment_create, name='treatment_create'),
    path('treatments/<int:pk>/', views.treatment_update, name='treatment_update'),

    path('appointments/', views.AppointmentListView.as_view(), name='appt_list'),
    path('appointments/new/', views.AppointmentCreateView.as_view(), name='appt_create'),
    path('appointments/<int:pk>/', views.AppointmentDetailView.as_view(), name='appt_detail'),   # NUEVO
    path('appointments/<int:pk>/edit/', views.AppointmentUpdateView.as_view(), name='appt_update'),
]
