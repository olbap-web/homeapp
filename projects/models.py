from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models

from families.models import FamilyGroup  # Ajusta el import según la app donde viva FamilyGroup


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Project(TimeStampedModel):
    STATUS_CHOICES = [
        ('planning', 'Planificación'),
        ('active', 'En Desarrollo'),
        ('maintenance', 'Mantenimiento'),
        ('completed', 'Completado'),
    ]

    title = models.CharField(max_length=200)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="projects")
    family_group = models.ForeignKey(
        FamilyGroup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
        verbose_name="Grupo Familiar",
    )
    project_manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_projects",
        verbose_name="Jefe de Proyecto",
    )
    client_name = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')
    deadline = models.DateField(blank=True, null=True)

    def __str__(self):
        return self.title

    def get_project_manager(self):
        """Retorna el jefe de proyecto asignado o, en su defecto, el owner."""
        return self.project_manager or self.owner

    def is_manager(self, user):
        return bool(user and user.is_authenticated and self.get_project_manager() == user)

    def get_team_users(self):
        """
        Retorna el queryset de usuarios elegibles del grupo familiar del proyecto
        (incluyendo owner del grupo, miembros activos y owner/manager del proyecto).
        """
        user_ids = set()
        if self.owner_id:
            user_ids.add(self.owner_id)
        if self.project_manager_id:
            user_ids.add(self.project_manager_id)
        if self.family_group:
            if self.family_group.owner_id:
                user_ids.add(self.family_group.owner_id)
            member_ids = self.family_group.members.values_list('id', flat=True)
            user_ids.update(member_ids)
            active_membership_user_ids = self.family_group.memberships.filter(
                is_active=True
            ).values_list('user_id', flat=True)
            user_ids.update(active_membership_user_ids)
        return User.objects.filter(id__in=user_ids).order_by('username')


class Feature(TimeStampedModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='features')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)
    priority = models.IntegerField(default=3)

    def __str__(self):
        return f"[{self.project.title}] {self.title}"


class FeatureComment(TimeStampedModel):
    """
    Registra el historial de avance, notas u observaciones de una funcionalidad.
    """
    feature = models.ForeignKey(Feature, on_delete=models.CASCADE, related_name='comments')
    comment = models.TextField(verbose_name="Observación / Comentario")
    user = models.ForeignKey(
            User,
            on_delete=models.SET_NULL,
            null=True,
            blank=True,
            verbose_name="Usuario que comenta",
        )

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Nota en {self.feature.title} ({self.created_at.strftime('%d/%m/%Y %H:%M')})"


class Task(TimeStampedModel):
    """
    Tarea concreta asociada a una funcionalidad (Feature) de un proyecto.
    """
    PRIORITY_CHOICES = [
        (1, 'Alta'),
        (2, 'Media'),
        (3, 'Baja'),
    ]

    feature = models.ForeignKey(Feature, on_delete=models.CASCADE, related_name='tasks')
    assignee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks',
        verbose_name="Usuario Asignado",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)
    
    is_incomplete = models.BooleanField(default=False, verbose_name="Incompleta / No terminada")
    
    priority = models.IntegerField(choices=PRIORITY_CHOICES, default=2)
    estimated_hours = models.DecimalField(
        max_digits=5, decimal_places=1, null=True, blank=True
    )

    class Meta:
        ordering = ['is_completed', 'priority', '-created_at']

    def __str__(self):
        return f"{self.feature.title} -> {self.title}"


class TaskComment(TimeStampedModel):
    """
    Bitácora de comentarios, cambios o iteraciones registrados sobre una tarea.
    """
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='task_comments',
    )
    comment = models.TextField(verbose_name="Comentario / Bitácora")
    is_iteration = models.BooleanField(default=False, verbose_name="Es iteración")

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        tag = "[Iteración] " if self.is_iteration else ""
        author_name = self.author.first_name or self.author.username if self.author else "Sistema"
        return f"{tag}{author_name} en {self.task.title} ({self.created_at.strftime('%d/%m/%Y %H:%M')})"


class Sprint(TimeStampedModel):
    """
    Iteración planificada dentro de un proyecto para agrupar tareas de sus funcionalidades.
    """
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='sprints')
    name = models.CharField(max_length=150)
    goal = models.TextField(blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    tasks = models.ManyToManyField(
        Task,
        through='SprintTask',
        related_name='sprints',
        blank=True,
    )

    class Meta:
        ordering = ['-is_active', '-created_at']

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError(
                {'end_date': 'La fecha de término no puede ser anterior a la de inicio.'}
            )

    def __str__(self):
        return f"[{self.project.title}] {self.name}"


class SprintTask(TimeStampedModel):
    """
    Relación entre Sprint y Task para mantener orden y evitar duplicados en un mismo sprint.
    """
    sprint = models.ForeignKey(Sprint, on_delete=models.CASCADE, related_name='sprint_tasks')
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='sprint_tasks')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['sprint', 'task'],
                name='unique_task_in_sprint',
            )
        ]

    def clean(self):
        super().clean()
        if self.sprint_id and self.task_id:
            if self.task.feature.project_id != self.sprint.project_id:
                raise ValidationError(
                    'La tarea seleccionada pertenece a otro proyecto distinto al del sprint.'
                )

    def __str__(self):
        return f"{self.sprint.name}: {self.task.title}"


class ProjectCharge(TimeStampedModel):
    CHARGE_TYPES = [
        ('server', 'Servidor / Hosting'),
        ('domain', 'Dominio'),
        ('development', 'Hito de Desarrollo'),
        ('maintenance', 'Soporte / Mensualidad'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='charges')
    concept = models.CharField(max_length=200)
    charge_type = models.CharField(max_length=20, choices=CHARGE_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    is_paid = models.BooleanField(default=False)
    is_recurrent = models.BooleanField(default=False)
    alert_enabled = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.concept} - {self.amount}"