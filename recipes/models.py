from django.db import models

# Create your models here.
from django.contrib.auth.models import User
from families.models import FamilyGroup


class Ingredient(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def get_name(self):
        return self.name

    def set_name(self, new_name: str):
        self.name = new_name
        self.save(update_fields=["name"])

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def get_name(self):
        return self.name

    def set_name(self, new_name: str):
        self.name = new_name
        self.save(update_fields=["name"])

    def __str__(self):
        return self.name


class Recipe(models.Model):
    VISIBILITY_CHOICES = [
        ("PRIVATE", "Privada"),
        ("GROUP", "Grupo"),
        ("PUBLIC", "Pública"),
    ]

    title = models.CharField(max_length=150)
    description = models.TextField(blank=True, null=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recipes")
    family_group = models.ForeignKey(FamilyGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name="recipes")
    visibility = models.CharField(max_length=10, choices=VISIBILITY_CHOICES, default="PRIVATE")
    prep_time_min = models.PositiveIntegerField(default=0)
    cook_time_min = models.PositiveIntegerField(default=0)
    servings = models.PositiveIntegerField(default=1)
    image = models.ImageField(upload_to="recipes/", blank=True, null=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name="recipes")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ---- GETTERS ----
    def get_total_time(self):
        return self.prep_time_min + self.cook_time_min

    def get_ingredients(self):
        return self.recipeingredient_set.all()

    def get_steps(self):
        return self.steps.order_by("order")

    def is_public(self):
        return self.visibility == "PUBLIC"

    # ---- SETTERS ----
    def set_visibility(self, visibility: str):
        if visibility in dict(self.VISIBILITY_CHOICES):
            self.visibility = visibility
            self.save(update_fields=["visibility"])

    def add_tag(self, tag: Tag):
        self.tags.add(tag)

    def remove_tag(self, tag: Tag):
        self.tags.remove(tag)

    def __str__(self):
        return f"{self.title} ({self.visibility})"


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    quantity = models.CharField(max_length=50, blank=True, null=True)
    unit = models.CharField(max_length=20, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.quantity or ''} {self.unit or ''} {self.ingredient.name}"


class Step(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField()
    text = models.TextField()

    def __str__(self):
        return f"Paso {self.order}: {self.text[:30]}"


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="favorites")
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="favorites")

    class Meta:
        unique_together = ("user", "recipe")

    def __str__(self):
        return f"{self.user.username} ❤️ {self.recipe.title}"
