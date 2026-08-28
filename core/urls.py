from django.urls import path
from core.views import HomeView, AboutView, DashboardView

app_name = "core"
urlpatterns = [
    # path('about/', AboutView.as_view(), name='about'),
    # path('dashboard', DashboardView.as_view(), name='dashboard'),
    # path('usuarios', FamilyGroupUsersView.as_view(), name='usuarios'),
]
