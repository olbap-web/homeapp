from django.urls import path
from . import views

app_name = "families"

urlpatterns = [
    path("", views.my_groups, name="my_groups"),
    path("create/", views.group_create, name="group_create"),
    path("<int:group_id>/", views.group_detail, name="group_detail"),
    
    path("<int:group_id>/invite/", views.invite_member, name="invite_member"),
    path("<int:group_id>/member/<int:membership_id>/remove/", views.remove_member, name="remove_member"),
    path("<int:group_id>/member/<int:membership_id>/reinstate/", views.reinstate_member, name="reinstate_member"),
    
    path("<int:group_id>/app/add/", views.add_app_to_group, name="add_app"),
    path("<int:group_id>/app/<int:fg_app_id>/toggle/", views.toggle_app_status, name="toggle_app"),
    
    path('grupo/cambiar/<int:group_id>/', views.switch_family_group, name='switch_family_group'),
]