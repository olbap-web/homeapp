from django.urls import path
from . import views

app_name = "recipes"

urlpatterns = [
    path("mine/", views.my_recipes, name="my_recipes"),
    # path("group/<int:group_id>/", views.group_recipes, name="group_recipes"),
    path("create/", views.recipe_create, name="recipe_create"),
    path("r/<int:pk>/", views.recipe_detail, name="recipe_detail"),
    path("r/<int:pk>/edit/", views.recipe_edit, name="recipe_edit"),
    path("r/<int:pk>/share/", views.share_recipe, name="share_recipe"),
    path("r/<int:pk>/group/", views.group_recipes, name="group_recipes"),
    path("r/<int:pk>/unshare/", views.unshare_recipe, name="unshare_recipe"),
]


