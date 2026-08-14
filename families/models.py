from django.db import models

# Create your models here.
from django.contrib.auth.models import User

from apps.models import App


class FamilyGroup(models.Model):
    name = models.CharField(max_length=150)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_groups")
    created_at = models.DateTimeField(auto_now_add=True)
    members = models.ManyToManyField(User, related_name='family_groups', blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ---- GETTERS ----
    def get_name(self):
        return self.name

    def get_owner(self):
        return self.owner

    def get_members(self):
        return self.members.all()

    # ---- SETTERS ----
    def set_name(self, new_name: str):
        self.name = new_name
        self.save(update_fields=["name"])

    def set_owner(self, new_owner: User):
        self.owner = new_owner
        self.save(update_fields=["owner"])

    def __str__(self):
        return f"{self.name} (Owner: {self.owner.username})"


class Membership(models.Model):
    ROLE_CHOICES = [
        ("OWNER", "Dueño"),
        ("ADMIN", "Administrador"),
        ("MEMBER", "Familiar"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    group = models.ForeignKey(FamilyGroup, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="MEMBER")
    is_active = models.BooleanField(default=True)

    # ---- GETTERS ----
    def get_role(self):
        return self.role

    def get_group(self):
        return self.group

    # ---- SETTERS ----
    def set_role(self, role: str):
        if role in dict(self.ROLE_CHOICES):
            self.role = role
            self.save(update_fields=["role"])

    def deactivate(self):
        self.is_active = False
        self.save(update_fields=["is_active"])

    def activate(self):
        self.is_active = True
        self.save(update_fields=["is_active"])

    def __str__(self):
        return f"{self.user.username} -> {self.group.name} ({self.role})"


class FamilyGroupApp(models.Model):
    family_group = models.ForeignKey(
                            FamilyGroup,
                            on_delete=models.PROTECT,
                            verbose_name="Grupo Familiar",
                            )
    app = models.ForeignKey(
                            App,
                            on_delete=models.PROTECT,
                            verbose_name="Aplicación",
                            )
    is_active = models.BooleanField(verbose_name="Es Activa", default=True,)
    
    class Meta:
        db_table="families_familygroup_app"
        


    def __str__(self):
        return f"{self.family_group.get_name()} - {self.app.name}"