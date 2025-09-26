# recipes/views.py
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from families.models import FamilyGroup, Membership
from .models import Recipe
from .forms import (
    ShareRecipeForm,
    RecipeForm,
    RecipeIngredientFormSet,
    StepFormSet,
)

# -------------------------------------------------------------------
# Helpers de permisos / consulta
# -------------------------------------------------------------------

def _is_group_member(user, group: FamilyGroup) -> bool:
    """Devuelve True si el usuario es miembro activo del grupo."""
    return Membership.objects.filter(group=group, user=user, is_active=True).exists()


def _can_view(user, recipe: Recipe) -> bool:
    """Permisos de visualización según visibilidad, owner y grupo."""
    if recipe.visibility == "PUBLIC":
        return True
    if user.is_authenticated and recipe.owner_id == user.id:
        return True
    if recipe.visibility == "GROUP" and recipe.family_group_id and user.is_authenticated:
        return _is_group_member(user, recipe.family_group)
    return False


# -------------------------------------------------------------------
# Helpers de UI: marcar campos con error (Bootstrap is-invalid)
# -------------------------------------------------------------------

def _add_invalid_css_to_form(form):
    """Agrega class is-invalid a los widgets de campos con error."""
    for name in form.errors:
        if name == "__all__":
            continue
        if name in form.fields:
            w = form.fields[name].widget
            w.attrs["class"] = (w.attrs.get("class", "") + " is-invalid").strip()


def _add_invalid_css_to_formset(formset):
    """Agrega class is-invalid a cada formulario del formset según errores."""
    for f in formset.forms:
        for name in f.errors:
            if name == "__all__":
                continue
            if name in f.fields:
                w = f.fields[name].widget
                w.attrs["class"] = (w.attrs.get("class", "") + " is-invalid").strip()


# -------------------------------------------------------------------
# Listados / Detalle
# -------------------------------------------------------------------

@login_required
def my_recipes(request):
    """Lista las recetas del usuario autenticado."""
    qs = (
        Recipe.objects
        .filter(owner=request.user)
        .select_related("family_group")
        .prefetch_related("tags")
        .order_by("-id")
    )
    return render(request, "recipes/list_my_recipes.html", {"recipes": qs})


@login_required
def group_recipes(request, group_id: int):
    """Lista recetas compartidas con un grupo específico (sólo miembros activos)."""
    group = get_object_or_404(FamilyGroup, pk=group_id)
    if not _is_group_member(request.user, group):
        messages.error(request, "No perteneces a este grupo.")
        return redirect("recipes:my_recipes")

    qs = (
        Recipe.objects
        .filter(visibility="GROUP", family_group=group)
        .select_related("owner")
        .order_by("-id")
    )
    return render(request, "recipes/list_group_recipes.html", {"group": group, "recipes": qs})


@login_required
def recipe_detail(request, pk: int):
    """Detalle de receta con control de acceso."""
    recipe = get_object_or_404(Recipe, pk=pk)
    if not _can_view(request.user, recipe):
        messages.error(request, "No tienes permiso para ver esta receta.")
        return redirect("recipes:my_recipes")

    return render(request, "recipes/detail.html", {"recipe": recipe})


# -------------------------------------------------------------------
# Compartir / Dejar de compartir con grupo
# -------------------------------------------------------------------

@login_required
@transaction.atomic
def share_recipe(request, pk: int):
    """Asigna la receta a un FamilyGroup (visibilidad GROUP)."""
    recipe = get_object_or_404(Recipe, pk=pk)
    if recipe.owner_id != request.user.id:
        messages.error(request, "Sólo el propietario puede compartir esta receta.")
        return redirect("recipes:recipe_detail", pk=recipe.id)

    if request.method == "POST":
        form = ShareRecipeForm(request.user, request.POST)
        if form.is_valid():
            group = form.cleaned_data["group"]
            # Seguridad extra: el owner debe pertenecer al grupo.
            if not _is_group_member(request.user, group):
                form.add_error("group", "No perteneces al grupo seleccionado.")
            else:
                recipe.family_group = group
                recipe.visibility = "GROUP"
                recipe.save(update_fields=["family_group", "visibility"])
                messages.success(request, f"Receta compartida con el grupo: {group.name}.")
                return redirect("recipes:recipe_detail", pk=recipe.id)

        # Invalido → marcar errores y renderizar
        _add_invalid_css_to_form(form)
    else:
        form = ShareRecipeForm(request.user, initial={"group": recipe.family_group_id})

    return render(request, "recipes/share_form.html", {"recipe": recipe, "form": form})


@login_required
@transaction.atomic
def unshare_recipe(request, pk: int):
    """Vuelve privada la receta (quita asociación de grupo)."""
    recipe = get_object_or_404(Recipe, pk=pk)
    if recipe.owner_id != request.user.id:
        messages.error(request, "Sólo el propietario puede dejar de compartir esta receta.")
        return redirect("recipes:recipe_detail", pk=recipe.id)

    recipe.visibility = "PRIVATE"
    recipe.family_group = None
    recipe.save(update_fields=["visibility", "family_group"])
    messages.success(request, "Esta receta ya no está compartida con un grupo.")
    return redirect("recipes:recipe_detail", pk=recipe.id)


# -------------------------------------------------------------------
# Crear / Editar con inline formsets (ingredientes y pasos)
# -------------------------------------------------------------------

@login_required
@transaction.atomic
def recipe_create(request):
    """Crea una receta con sus ingredientes y pasos (mínimo 1 paso)."""
    if request.method == "POST":
        form = RecipeForm(request.user, request.POST, request.FILES)
        ing_formset = RecipeIngredientFormSet(request.POST, prefix="ings")
        step_formset = StepFormSet(request.POST, prefix="steps")

        # Validaciones básicas
        form_valid = form.is_valid()
        ing_valid = ing_formset.is_valid()
        step_valid = step_formset.is_valid()

        # Validación cruzada: si es GROUP, debe pertenecer al grupo
        if form_valid:
            # Aún no guardamos; revisamos pertenencia si aplica
            visibility = form.cleaned_data.get("visibility")
            family_group = form.cleaned_data.get("family_group")
            if visibility == "GROUP" and family_group and not _is_group_member(request.user, family_group):
                form.add_error("family_group", "No perteneces al grupo seleccionado.")
                form_valid = False

        # Debe haber al menos 1 paso no marcado para eliminar
        if step_valid:
            valid_steps = [f for f in step_formset.cleaned_data if f and not f.get("DELETE")]
            if len(valid_steps) == 0:
                form.add_error(None, "Agrega al menos un paso.")
                step_valid = False

        if form_valid and ing_valid and step_valid:
            recipe: Recipe = form.save(commit=False)
            recipe.owner = request.user
            recipe.save()
            form.save_m2m()

            ing_formset.instance = recipe
            step_formset.instance = recipe
            ing_formset.save()
            step_formset.save()

            messages.success(request, "Receta creada correctamente.")
            return redirect("recipes:recipe_detail", pk=recipe.id)

        # Si llegamos aquí, hay errores → marcar CSS
        _add_invalid_css_to_form(form)
        _add_invalid_css_to_formset(ing_formset)
        _add_invalid_css_to_formset(step_formset)

    else:
        form = RecipeForm(request.user)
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
    """Edita receta existente; valida ownership, grupo y pasos."""
    recipe = get_object_or_404(Recipe, pk=pk)
    if recipe.owner_id != request.user.id:
        messages.error(request, "Sólo el propietario puede editar la receta.")
        return redirect("recipes:recipe_detail", pk=recipe.id)

    if request.method == "POST":
        form = RecipeForm(request.user, request.POST, request.FILES, instance=recipe)
        ing_formset = RecipeIngredientFormSet(request.POST, instance=recipe, prefix="ings")
        step_formset = StepFormSet(request.POST, instance=recipe, prefix="steps")

        form_valid = form.is_valid()
        ing_valid = ing_formset.is_valid()
        step_valid = step_formset.is_valid()

        # Validación cruzada de grupo si aplica
        if form_valid:
            visibility = form.cleaned_data.get("visibility")
            family_group = form.cleaned_data.get("family_group")
            if visibility == "GROUP" and family_group and not _is_group_member(request.user, family_group):
                form.add_error("family_group", "No perteneces al grupo seleccionado.")
                form_valid = False

        # Debe quedar al menos 1 paso
        if step_valid:
            valid_steps = [f for f in step_formset.cleaned_data if f and not f.get("DELETE")]
            if len(valid_steps) == 0:
                form.add_error(None, "Agrega al menos un paso.")
                step_valid = False

        if form_valid and ing_valid and step_valid:
            recipe = form.save(commit=False)
            recipe.save()
            form.save_m2m()
            ing_formset.save()
            step_formset.save()

            messages.success(request, "Receta actualizada.")
            return redirect("recipes:recipe_detail", pk=recipe.id)

        # Marcar CSS en errores
        _add_invalid_css_to_form(form)
        _add_invalid_css_to_formset(ing_formset)
        _add_invalid_css_to_formset(step_formset)

    else:
        form = RecipeForm(request.user, instance=recipe)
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
