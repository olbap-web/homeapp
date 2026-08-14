from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth import logout
from django.urls import reverse
from django.utils import timezone

from apps.models import App
from core.models import Session
from families.models import FamilyGroup, FamilyGroupApp


class ActiveAppMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        # ---------------------------------------------------------------------
        # 1. BYPASS INICIAL
        # ---------------------------------------------------------------------
        if not request.user.is_authenticated:
            return None

        if request.resolver_match and request.resolver_match.app_name == 'admin':
            return None

        # Interceptar Logout
        if request.resolver_match and request.resolver_match.url_name == 'logout':
            Session.objects.filter(
                user=request.user,
                is_active=True,
                closed_at__isnull=True
            ).update(is_active=False, closed_at=timezone.now())
            return None

        login_url = reverse('login')
        # URL del panel/dashboard central (ajusta el url_name si es diferente)
        panel_url = reverse('dashboard') 

        # ---------------------------------------------------------------------
        # 2. OBTENER O CREAR LA SESIÓN ACTIVA (Única fuente de verdad)
        # ---------------------------------------------------------------------
        active_session = Session.objects.filter(
            user=request.user,
            is_active=True,
            closed_at__isnull=True
        ).select_related('family_group', 'app').first()

        # Si no existe ninguna sesión activa
        if not active_session:
            family_group = FamilyGroup.objects.filter(
                memberships__user=request.user,
                memberships__is_active=True
            ).first()

            if not family_group:
                logout(request)
                messages.error(request, "Acceso denegado: No posees un Grupo Familiar asignado.")
                return redirect(login_url)

            fg_app = FamilyGroupApp.objects.filter(
                family_group=family_group, 
                is_active=True
            ).select_related('app').first()

            active_session = Session.objects.create(
                user=request.user,
                family_group=family_group,
                app=fg_app.app if fg_app else None,
                is_active=True
            )

        # ---------------------------------------------------------------------
        # 3. VALIDAR QUE LA SESIÓN SEA VÁLIDA (Membresía activa)
        # ---------------------------------------------------------------------
        is_member = FamilyGroup.objects.filter(
            id=active_session.family_group_id,
            memberships__user=request.user,
            memberships__is_active=True
        ).exists()

        if not is_member:
            active_session.is_active = False
            active_session.closed_at = timezone.now()
            active_session.save(update_fields=['is_active', 'closed_at'])
            
            logout(request)
            messages.error(request, "Ya no tienes acceso al Grupo Familiar de esta sesión.")
            return redirect(login_url)

        # Inyectamos SIEMPRE la sesión activa en el request
        request.active_session = active_session

        # ---------------------------------------------------------------------
        # 4. CONTROL DE ACCESO Y SINCRONIZACIÓN DE LA APP
        # ---------------------------------------------------------------------
        current_app = App.get_app_by_request(request)
        
        # Si la ruta actual corresponde a una App del sistema
        if isinstance(current_app, App):
            # Validamos si la app está habilitada para el grupo familiar activo
            app_belongs_to_group = FamilyGroupApp.objects.filter(
                family_group=active_session.family_group,
                app=current_app,
                is_active=True
            ).exists()

            # Caso 1: NO TIENE PERMISOS -> Bloquear y redirigir al panel
            if not app_belongs_to_group:
                # Si en la sesión figuraba esta app, la desvinculamos
                if active_session.app == current_app:
                    active_session.app = None
                    active_session.save(update_fields=['app'])
                
                messages.warning(
                    request, 
                    f"El grupo '{active_session.family_group.name}' no tiene acceso a la aplicación solicitada."
                )
                return redirect(panel_url)

            # Caso 2: TIENE PERMISOS -> Sincronizar la app activa en la sesión
            if request.method == 'GET' and active_session.app != current_app:
                active_session.app = current_app
                active_session.save(update_fields=['app'])

        return None