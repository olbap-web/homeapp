# recipes/forms.py
from django import forms
from django.forms import inlineformset_factory

from families.models import FamilyGroup
from .models import Recipe, RecipeIngredient, Step, Ingredient


class ShareRecipeForm(forms.Form):
    """Formulario para compartir/cambiar una receta al grupo del que el usuario es miembro."""
    group = forms.ModelChoiceField(
        label="Selecciona un grupo",
        queryset=FamilyGroup.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"})
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sólo grupos donde el usuario es miembro activo
        self.fields["group"].queryset = (
            FamilyGroup.objects.filter(memberships__user=user, memberships__is_active=True)
            .distinct()
            .order_by("name")
        )


class RecipeForm(forms.ModelForm):
    """Crear/editar receta: permite definir visibilidad y (opcional) grupo."""
    class Meta:
        model = Recipe
        fields = [
            "title",
            "description",
            "image",
            "prep_time_min",
            "cook_time_min",
            "servings",
            "visibility",
            "family_group",
            "tags",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Título de la receta"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Descripción / notas"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "prep_time_min": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "cook_time_min": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "servings": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "visibility": forms.Select(attrs={"class": "form-select"}),
            "family_group": forms.Select(attrs={"class": "form-select"}),
            "tags": forms.SelectMultiple(attrs={"class": "form-select"}),
        }

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sólo permitir elegir grupos donde el usuario es miembro activo
        self.fields["family_group"].queryset = (
            FamilyGroup.objects.filter(memberships__user=user, memberships__is_active=True)
            .distinct()
            .order_by("name")
        )
        # Si la visibilidad no es GROUP, este campo no es obligatorio
        self.fields["family_group"].required = False

    def clean(self):
        cleaned = super().clean()
        vis = cleaned.get("visibility")
        grp = cleaned.get("family_group")
        # Si es visibilidad de Grupo, debe seleccionar un grupo
        if vis == "GROUP" and not grp:
            self.add_error("family_group", "Debes seleccionar un grupo si la visibilidad es 'Grupo'.")
        return cleaned


class RecipeIngredientForm(forms.ModelForm):
    class Meta:
        model = RecipeIngredient
        fields = ["ingredient", "quantity", "unit", "notes"]
        widgets = {
            "ingredient": forms.Select(attrs={"class": "form-select"}),
            "quantity": forms.TextInput(attrs={"class": "form-control", "placeholder": "p.ej. 2"}),
            "unit": forms.TextInput(attrs={"class": "form-control", "placeholder": "p.ej. cda, g, taza"}),
            "notes": forms.TextInput(attrs={"class": "form-control", "placeholder": "opcional"}),
        }


class StepForm(forms.ModelForm):
    class Meta:
        model = Step
        fields = ["order", "text"]
        widgets = {
            "order": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "text": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Describe el paso..."}),
        }


# Formsets inline para ingredientes y pasos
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

class RecipeIngredientForm(forms.ModelForm):
    # Campo opcional para crear un ingrediente nuevo si no seleccionas uno
    ingredient_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Escribe un nuevo ingrediente (si no lo encuentras)"
        })
    )

    class Meta:
        model = RecipeIngredient
        fields = ["ingredient", "ingredient_name", "quantity", "unit", "notes"]
        widgets = {
            "ingredient": forms.Select(attrs={"class": "form-select"}),
            "quantity": forms.TextInput(attrs={"class": "form-control", "placeholder": "p.ej. 2"}),
            "unit": forms.TextInput(attrs={"class": "form-control", "placeholder": "p.ej. cda, g, taza"}),
            "notes": forms.TextInput(attrs={"class": "form-control", "placeholder": "opcional"}),
        }

    def clean(self):
        cleaned = super().clean()
        ing_obj = cleaned.get("ingredient")
        ing_name = (cleaned.get("ingredient_name") or "").strip()

        # Si no seleccionó del select pero sí escribió un nombre: creamos/get_or_create
        if not ing_obj and ing_name:
            ing_obj, _ = Ingredient.objects.get_or_create(name=ing_name)
            cleaned["ingredient"] = ing_obj

        # Si no hay ingrediente y el formulario no está marcado para borrar, error
        if not ing_obj and not self.cleaned_data.get("DELETE", False):
            raise forms.ValidationError("Selecciona un ingrediente o escribe uno nuevo.")
        return cleaned


RecipeIngredientFormSet = inlineformset_factory(
    parent_model=Recipe,
    model=RecipeIngredient,
    form=RecipeIngredientForm,
    extra=1,
    can_delete=True,
)

# (StepForm y StepFormSet igual que ya tienes)
