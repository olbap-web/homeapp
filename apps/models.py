from django.db import models


class App(models.Model):
    name = models.CharField(
        verbose_name="Nombre de Aplicación",
        max_length=255,
        blank=False,
        null=False,
    )
    url = models.CharField(
        verbose_name="URL de Aplicación",
        max_length=255,
        blank=False,
        null=False,
    )
    icon = models.CharField(
        verbose_name="Icono de Aplicación",
        max_length=255,
        blank=False,
        default="bi bi-house-door",
        null=True,
    )
    order = models.IntegerField(
        verbose_name="Orden",
        null=False,
        default=1,
        blank=False,
    )

    class Meta:
        db_table = "core_app"
        verbose_name = "Aplicación"
        verbose_name_plural = "Aplicaciones"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    @classmethod
    def get_navbar_menu(cls, family_group):
        """
        Retorna las aplicaciones activas asignadas al grupo familiar
        ordenadas por el campo 'order'.
        """
        if not family_group:
            return cls.objects.none()

        return cls.objects.filter(
            familygroupapp__family_group=family_group,
            familygroupapp__is_active=True
        ).distinct().order_by('order')

    @classmethod
    def get_app_by_request(cls, request):
        if not request.resolver_match:
            return None

        # Excepciones de sistema evaluando la vista raíz/específica
        # Usamos view_name o verificamos que no tenga namespace
        if request.resolver_match.app_name == 'admin':
            return None
        # print(request.resolver_match.url_name)
        
        if request.resolver_match.app_name == 'families' and request.resolver_match.url_name == 'switch_family_group':
            return None
        
        # Solo excluir el login/logout/dashboard GENERAL (sin namespace)
        if not request.resolver_match.app_name and request.resolver_match.url_name in ['logout', 'login']:
            return None

        view_name = request.resolver_match.view_name  # Ej: 'projects:dashboard'
        url_name = request.resolver_match.url_name    # Ej: 'dashboard'
        app_name = request.resolver_match.app_name    # Ej: 'projects'

        # 1. Coincidencia exacta por view_name (Ej: 'projects:dashboard')
        app = cls.objects.filter(url=view_name).first()
        if app:
            return app

        # 2. Coincidencia por namespace (Ej: 'projects:')
        if app_name:
            app = cls.objects.filter(url__startswith=f"{app_name}:").first()
            if app:
                return app

            app = cls.objects.filter(url=app_name).first()
            if app:
                return app

        # 3. Coincidencia directa por url_name (solo si no pertenece a un namespace)
        if url_name and not app_name:
            app = cls.objects.filter(url=url_name).first()
            if app:
                return app

        return None