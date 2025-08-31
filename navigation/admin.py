from django.contrib import admin

# Register your models here.


from django.contrib import admin
from .models import Menu, MenuItem

class MenuItemInline(admin.TabularInline):
    model = MenuItem
    extra = 0

@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    inlines = [MenuItemInline]

@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'menu', 'parent', 'order', 'visibility', 'is_active')
    list_filter = ('menu', 'visibility', 'is_active',)
    search_fields = ('title', 'url_name', 'external_url')
