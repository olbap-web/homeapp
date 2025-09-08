from django.urls import path
from . import views

app_name = 'word_search'

urlpatterns = [
    path('', views.sopa_index, name='sopa_index'),
    path('new', views.sopa_new, name='sopa_new'),
    path('<int:play_id>/', views.sopa_play, name='sopa_play'),
    path('<int:play_id>/found', views.sopa_found, name='sopa_found'),
    path('<int:play_id>/finish', views.sopa_finish, name='sopa_finish'),
    path('leaderboard', views.sopa_leaderboard, name='sopa_leaderboard'),
]
