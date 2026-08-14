# recipes/views.py
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .models import Recipe
from .forms import (
    RecipeForm,
    RecipeIngredientFormSet,
    StepFormSet,
)

from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Ingredient

@login_required
@require_POST
def quick_create_ingredient(request):
    """Crea un ingrediente vía AJAX y responde en JSON."""
    name = request.POST.get("name", "").strip().capitalize()

    if not name:
        return JsonResponse({"success": False, "message": "El nombre no puede estar vacío."}, status=400)

    # Evitamos duplicados
    ingredient, created = Ingredient.objects.get_or_create(name=name)

    return JsonResponse({
        "success": True,
        "id": ingredient.id,
        "name": ingredient.name,
        "created": created
    })


# -------------------------------------------------------------------
# Helpers de UI (Añaden clase is-invalid en caso de error)
# -------------------------------------------------------------------

def _add_invalid_css_to_form(form):
    for name in form.errors:
        if name == "__all__":
            continue
        if name in form.fields:
            w = form.fields[name].widget
            w.attrs["class"] = (w.attrs.get("class", "") + " is-invalid").strip()


def _add_invalid_css_to_formset(formset):
    for f in formset.forms:
        for name in f.errors:
            if name == "__all__":
                continue
            if name in f.fields:
                w = f.fields[name].widget
                w.attrs["class"] = (w.attrs.get("class", "") + " is-invalid").strip()


# -------------------------------------------------------------------
# Listado y Detalle
# -------------------------------------------------------------------

@login_required
def my_recipes(request):
    """Muestra todas las recetas del recetario general."""
    qs = Recipe.objects.select_related("owner").prefetch_related("tags").order_by("-id")
    return render(request, "recipes/list_my_recipes.html", {"recipes": qs})


@login_required
def recipe_detail(request, pk: int):
    """Detalle de una receta."""
    recipe = get_object_or_404(Recipe, pk=pk)
    return render(request, "recipes/detail.html", {"recipe": recipe})


# -------------------------------------------------------------------
# Crear y Editar Recetas
# -------------------------------------------------------------------

@login_required
@transaction.atomic
def recipe_create(request):
    """Crea una receta comunitaria."""
    if request.method == "POST":
        form = RecipeForm(request.POST, request.FILES)
        ing_formset = RecipeIngredientFormSet(request.POST, prefix="ings")
        step_formset = StepFormSet(request.POST, prefix="steps")

        form_valid = form.is_valid()
        ing_valid = ing_formset.is_valid()
        step_valid = step_formset.is_valid()

        # Validación: al menos 1 paso válido
        if step_valid:
            valid_steps = [f for f in step_formset.cleaned_data if f and not f.get("DELETE")]
            if len(valid_steps) == 0:
                form.add_error(None, "Agrega al menos un paso en la preparación.")
                step_valid = False

        if form_valid and ing_valid and step_valid:
            recipe: Recipe = form.save(commit=False)
            recipe.owner = request.user
            recipe.visibility = "PUBLIC"
            recipe.save()
            form.save_m2m()

            ing_formset.instance = recipe
            step_formset.instance = recipe
            ing_formset.save()
            step_formset.save()

            messages.success(request, f"¡Receta '{recipe.title}' creada con éxito!")
            return redirect("recipes:recipe_detail", pk=recipe.id)

        _add_invalid_css_to_form(form)
        _add_invalid_css_to_formset(ing_formset)
        _add_invalid_css_to_formset(step_formset)

    else:
        form = RecipeForm()
        ing_formset = RecipeIngredientFormSet(prefix="ings")
        step_formset = StepFormSet(prefix="steps")

    return render(
        request,
        "recipes/recipe_form.html",
        {
            "form": form,
            "ing_formset": ing_formset,
            "step_formset": step_formset,
            "is_edit": False,
        },
    )


@login_required
@transaction.atomic
def recipe_edit(request, pk: int):
    """Edita una receta comunitaria."""
    recipe = get_object_or_404(Recipe, pk=pk)

    if request.method == "POST":
        form = RecipeForm(request.POST, request.FILES, instance=recipe)
        ing_formset = RecipeIngredientFormSet(request.POST, instance=recipe, prefix="ings")
        step_formset = StepFormSet(request.POST, instance=recipe, prefix="steps")

        form_valid = form.is_valid()
        ing_valid = ing_formset.is_valid()
        step_valid = step_formset.is_valid()

        if step_valid:
            valid_steps = [f for f in step_formset.cleaned_data if f and not f.get("DELETE")]
            if len(valid_steps) == 0:
                form.add_error(None, "La receta debe tener al menos un paso de preparación.")
                step_valid = False

        if form_valid and ing_valid and step_valid:
            recipe = form.save(commit=False)
            recipe.save()
            form.save_m2m()
            ing_formset.save()
            step_formset.save()

            messages.success(request, "Receta actualizada correctamente.")
            return redirect("recipes:recipe_detail", pk=recipe.id)

        _add_invalid_css_to_form(form)
        _add_invalid_css_to_formset(ing_formset)
        _add_invalid_css_to_formset(step_formset)

    else:
        form = RecipeForm(instance=recipe)
        ing_formset = RecipeIngredientFormSet(instance=recipe, prefix="ings")
        step_formset = StepFormSet(instance=recipe, prefix="steps")

    return render(
        request,
        "recipes/recipe_form.html",
        {
            "form": form,
            "ing_formset": ing_formset,
            "step_formset": step_formset,
            "is_edit": True,
            "recipe": recipe,
        },
    )