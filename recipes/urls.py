from django.urls import path
from . import views

app_name = "recipes"

urlpatterns = [
    path("mine/", views.my_recipes, name="my_recipes"),
    # path("group/<int:group_id>/", views.group_recipes, name="group_recipes"),
    path("create/", views.recipe_create, name="recipe_create"),
    path("d/<int:pk>/", views.recipe_detail, name="recipe_detail"),
    path("d/<int:pk>/edit/", views.recipe_edit, name="recipe_edit"),
    path("d/<int:pk>/share/", views.share_recipe, name="share_recipe"),
    path("d/<int:pk>/group/", views.group_recipes, name="group_recipes"),
    path("d/<int:pk>/unshare/", views.unshare_recipe, name="unshare_recipe"),
]


