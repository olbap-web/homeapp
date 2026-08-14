from django.contrib import admin

# Register your models here.
from .models import FamilyGroup, Membership, FamilyGroupApp


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 1
    autocomplete_fields = ["user"]


@admin.register(FamilyGroup)
class FamilyGroupAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "owner", "created_at")
    search_fields = ("name", "owner__username")
    list_filter = ("created_at",)
    filter_horizontal = ('members',)
    inlines = [MembershipInline]


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "group", "role", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("user__username", "group__name")
    autocomplete_fields = ["user", "group"]


admin.site.register(FamilyGroupApp)