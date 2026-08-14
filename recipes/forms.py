# recipes/forms.py
from django import forms
from django.forms import inlineformset_factory
from .models import Recipe, RecipeIngredient, Step, Ingredient


class IngredientForm(forms.ModelForm):
    """Formulario para crear nuevos ingredientes en el catálogo general."""
    class Meta:
        model = Ingredient
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control", 
                "placeholder": "Ej: Harina de trigo, Leche entera, Sal..."
            }),
        }

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip().capitalize()
        if Ingredient.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("Este ingrediente ya existe en el catálogo.")
        return name


class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = [
            "title",
            "description",
            "image",
            "prep_time_min",
            "cook_time_min",
            "servings",
            "tags",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Título de la receta"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Descripción / notas"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "prep_time_min": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "cook_time_min": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "servings": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "tags": forms.SelectMultiple(attrs={"class": "form-select"}),
        }


class RecipeIngredientForm(forms.ModelForm):
    """Solo selecciona ingredientes existentes y sus cantidades."""
    class Meta:
        model = RecipeIngredient
        fields = ["ingredient", "quantity", "unit", "notes"]
        widgets = {
            "ingredient": forms.Select(attrs={"class": "form-select"}),
            "quantity": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: 2"}),
            "unit": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: tazas, g, cda"}),
            "notes": forms.TextInput(attrs={"class": "form-control", "placeholder": "Notas (opcional)"}),
        }


class StepForm(forms.ModelForm):
    class Meta:
        model = Step
        fields = ["order", "text"]
        widgets = {
            "order": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "text": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Describe el paso..."}),
        }


RecipeIngredientFormSet = inlineformset_factory(
    parent_model=Recipe,
    model=RecipeIngredient,
    form=RecipeIngredientForm,
    extra=1,
    can_delete=True,
)

StepFormSet = inlineformset_factory(
    parent_model=Recipe,
    model=Step,
    form=StepForm,
    extra=1,
    can_delete=True,
)