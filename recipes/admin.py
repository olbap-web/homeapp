from django.contrib import admin

# Register your models here.
from .models import Ingredient, Tag, Recipe, RecipeIngredient, Step, Favorite


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1
    autocomplete_fields = ["ingredient"]


class StepInline(admin.TabularInline):
    model = Step
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "owner", "family_group", "visibility", "servings", "created_at")
    list_filter = ("visibility", "family_group", "tags")
    search_fields = ("title", "description", "owner__username")
    autocomplete_fields = ["owner", "family_group", "tags"]
    inlines = [RecipeIngredientInline, StepInline]


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    list_display = ("id", "name")


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    list_display = ("id", "name")


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "recipe")
    search_fields = ("user__username", "recipe__title")
    autocomplete_fields = ["user", "recipe"]
