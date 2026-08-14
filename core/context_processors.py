# core/context_processors.py
from apps.models import App
from families.models import FamilyGroup

def navigation_menu(request):
    context = {
        'navbar_apps': [],
        'current_family_group': None,
        'user_family_groups': [], # LISTA DE GRUPOS
        'active_app': None,
    }

    if request.user.is_authenticated:
        session = getattr(request, 'active_session', None)

        # 1. Obtener todos los grupos a los que pertenece el usuario
        context['user_family_groups'] = FamilyGroup.objects.filter(
            memberships__user=request.user,
            memberships__is_active=True
        ).distinct()

        # 2. Datos de la sesión activa actual
        if session and session.family_group:
            context['current_family_group'] = session.family_group
            context['active_app'] = session.app
            context['navbar_apps'] = App.get_navbar_menu(session.family_group)

    return context