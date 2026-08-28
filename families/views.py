from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import FamilyGroupForm, InviteMemberForm
from .models import FamilyGroup, Membership, FamilyGroupApp

from recipes.models import Recipe
from apps.models import App 

from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import Session

@login_required
@require_POST
def switch_family_group(request, group_id):
    # 1. Validar que pertenece al nuevo grupo
    new_group = get_object_or_404(
        FamilyGroup, 
        id=group_id, 
        memberships__user=request.user, 
        memberships__is_active=True
    )

    # 2. Buscar la app activa principal del nuevo grupo
    fg_app = FamilyGroupApp.objects.filter(family_group=new_group, is_active=True).first()
    new_app = fg_app.app if fg_app else None

    # 3. Buscar la sesión activa actual del usuario
    active_session = Session.objects.filter(
        user=request.user,
        is_active=True,
        closed_at__isnull=True
    ).first()

    if active_session:
        # Reutilizamos la sesión existente actualizando sus referencias
        active_session.family_group = new_group
        active_session.app = new_app
        active_session.save(update_fields=['family_group', 'app'])
    else:
        # Si por alguna razón no tenía sesión activa previa, se crea la única activa
        active_session = Session.objects.create(
            user=request.user,
            family_group=new_group,
            app=new_app,
            is_active=True
        )

    # 4. Mensajes de respuesta al usuario
    if new_app:
        messages.success(request, f"Cambiado al grupo: {new_group.name}")
    else:
        messages.warning(request, f"Cambiaste a '{new_group.name}', pero este grupo no tiene aplicaciones activas.")

    next_url = request.META.get('HTTP_REFERER')
    return redirect(next_url if next_url else 'home')



def _user_groups_qs(user):
    return FamilyGroup.objects.filter(memberships__user=user, memberships__is_active=True).distinct()


def _is_owner(user, group: FamilyGroup) -> bool:
    return group.owner_id == user.id


@login_required
def my_groups(request):
    groups = _user_groups_qs(request.user).order_by("-created_at")
    return render(request, "families/my_groups.html", {"groups": groups})


@login_required
@transaction.atomic
def group_create(request):
    if request.method == "POST":
        form = FamilyGroupForm(request.POST)
        if form.is_valid():
            group: FamilyGroup = form.save(commit=False)
            group.owner = request.user
            group.save()
            Membership.objects.get_or_create(
                user=request.user, group=group, defaults={"role": "OWNER", "is_active": True}
            )
            messages.success(request, "Grupo creado correctamente.")
            return redirect("families:group_detail", group_id=group.id)
        else:
            messages.error(request, "Revisa el formulario.")
    else:
        form = FamilyGroupForm()
    return render(request, "families/group_form.html", {"form": form})




@login_required
def group_detail(request, group_id: int):
    group = get_object_or_404(FamilyGroup, pk=group_id)
    is_member = Membership.objects.filter(group=group, user=request.user, is_active=True).exists()
    
    if not is_member:
        messages.error(request, "No tienes acceso a este grupo.")
        return redirect("families:my_groups")

    members = Membership.objects.filter(group=group, is_active=True).select_related("user")
    past_members = Membership.objects.filter(group=group, is_active=False).select_related("user").order_by("-id")
    
    can_invite = _is_owner(request.user, group) 
    
    # Usuarios
    users_in_group_ids = list(Membership.objects.filter(group=group).values_list('user_id', flat=True))
    available_users = User.objects.exclude(id__in=users_in_group_ids).order_by('username')

    # 1. Aplicaciones ya vinculadas al grupo (activas e inactivas)
    group_apps = FamilyGroupApp.objects.filter(family_group=group).select_related('app')
    
    # 2. Aplicaciones disponibles (excluyendo las que ya están vinculadas)
    linked_app_ids = list(group_apps.values_list('app_id', flat=True))
    available_apps = App.objects.exclude(id__in=linked_app_ids)

    return render(
        request,
        "families/group_detail.html",
        {
            "group": group,
            "members": members,
            "past_members": past_members,
            "can_invite": can_invite,
            "available_users": available_users,
            "group_apps": group_apps,
            "available_apps": available_apps,
        },
    )

@login_required
@transaction.atomic
def invite_member(request, group_id: int):
    group = get_object_or_404(FamilyGroup, pk=group_id)
    if not _is_owner(request.user, group):
        messages.error(request, "Sólo el propietario del grupo puede invitar miembros.")
        return redirect("families:group_detail", group_id=group.id)

    if request.method != "POST":
        return redirect("families:group_detail", group_id=group.id)

    form = InviteMemberForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Revisa los datos del formulario de invitación.")
        return redirect("families:group_detail", group_id=group.id)

    ident = form.cleaned_data["username_or_email"].strip()
    role = form.cleaned_data["role"]

    user = (
        User.objects.filter(username__iexact=ident).first()
        or User.objects.filter(email__iexact=ident).first()
    )

    if not user:
        messages.error(request, "No se encontró un usuario con ese nombre o email.")
        return redirect("families:group_detail", group_id=group.id)

    member, created = Membership.objects.get_or_create(
        user=user, group=group, defaults={"role": role, "is_active": True}
    )
    if not created:
        changed = False
        if member.role != role:
            member.role = role
            changed = True
        if not member.is_active:
            member.is_active = True
            changed = True
        if changed:
            member.save(update_fields=["role", "is_active"])
        messages.info(
            request,
            "El usuario ya era miembro. Se actualizaron sus permisos."
            if changed else "El usuario ya es miembro activo."
        )
    else:
        messages.success(request, f"{user.username} fue añadido al grupo.")

    return redirect("families:group_detail", group_id=group.id)


@login_required
@transaction.atomic
def remove_member(request, group_id: int, membership_id: int):
    group = get_object_or_404(FamilyGroup, pk=group_id)
    member = get_object_or_404(Membership, pk=membership_id, group=group)

    if not _is_owner(request.user, group):
        messages.error(request, "Sólo el propietario puede quitar miembros.")
        return redirect("families:group_detail", group_id=group.id)

    if member.user_id == group.owner_id:
        messages.error(request, "No puedes quitar al propietario del grupo.")
        return redirect("families:group_detail", group_id=group.id)

    member.is_active = False
    member.save(update_fields=["is_active"])
    messages.success(request, f"Se quitó a {member.user.username} del grupo.")
    return redirect("families:group_detail", group_id=group.id)


@login_required
@transaction.atomic
def reinstate_member(request, group_id: int, membership_id: int):
    group = get_object_or_404(FamilyGroup, pk=group_id)
    member = get_object_or_404(Membership, pk=membership_id, group=group)

    if not _is_owner(request.user, group):
        messages.error(request, "Sólo el propietario puede re-invitar miembros.")
        return redirect("families:group_detail", group_id=group.id)

    if member.is_active:
        messages.info(request, f"{member.user.username} ya es miembro activo.")
        return redirect("families:group_detail", group_id=group.id)

    member.is_active = True
    member.save(update_fields=["is_active"])
    messages.success(request, f"{member.user.username} fue re-invitado (reactivado) en el grupo.")
    return redirect("families:group_detail", group_id=group.id)

@login_required
@require_POST
@transaction.atomic
def add_app_to_group(request, group_id: int):
    group = get_object_or_404(FamilyGroup, pk=group_id)
    
    if not _is_owner(request.user, group):
        messages.error(request, "Sólo el propietario puede añadir aplicaciones al grupo.")
        return redirect("families:group_detail", group_id=group.id)

    app_id = request.POST.get("app_id")
    app = get_object_or_404(App, pk=app_id)

    # Creamos la relación entre el grupo y la app
    fg_app, created = FamilyGroupApp.objects.get_or_create(
        family_group=group, 
        app=app,
        defaults={"is_active": True}
    )
    
    if created:
        messages.success(request, f"La aplicación '{app.name}' fue vinculada al grupo.")
    else:
        messages.info(request, f"La aplicación '{app.name}' ya estaba vinculada.")

    return redirect("families:group_detail", group_id=group.id)


@login_required
@transaction.atomic
def toggle_app_status(request, group_id: int, fg_app_id: int):
    group = get_object_or_404(FamilyGroup, pk=group_id)
    
    if not _is_owner(request.user, group):
        messages.error(request, "Sólo el propietario puede modificar las aplicaciones.")
        return redirect("families:group_detail", group_id=group.id)

    # Buscamos la relación específica
    fg_app = get_object_or_404(FamilyGroupApp, pk=fg_app_id, family_group=group)

    # Cambiamos el estado al opuesto actual (True -> False o False -> True)
    fg_app.is_active = not fg_app.is_active
    fg_app.save(update_fields=["is_active"])

    estado = "activada" if fg_app.is_active else "desactivada"
    messages.success(request, f"La aplicación '{fg_app.app.name}' ha sido {estado}.")
    
    return redirect("families:group_detail", group_id=group.id)

