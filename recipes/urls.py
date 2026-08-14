from django.urls import path
from . import views

app_name = "recipes"

urlpatterns = [
    path("mine/", views.my_recipes, name="my_recipes"),
    path("create/", views.recipe_create, name="recipe_create"),
    path("d/<int:pk>/", views.recipe_detail, name="recipe_detail"),
    path("d/<int:pk>/edit/", views.recipe_edit, name="recipe_edit"),
    # path("ingredients/", views.ingredient_list_create, name="ingredient_list_create"), # <--- NUEVA RUTA
    path("ingredients/quick-create/", views.quick_create_ingredient, name="quick_create_ingredient"),
]