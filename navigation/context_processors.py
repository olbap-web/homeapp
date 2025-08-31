from .models import MenuItem, Menu

def _user_can_see(item, user):
    # Visibilidad básica
    if item.visibility == item.Visibility.PUBLIC:
        pass  # visible para todos
    elif item.visibility == item.Visibility.AUTHENTICATED and not user.is_authenticated:
        return False
    # BOTH = visible para ambos estados

    # Si configuraste roles o permisos, revisa
    if item.groups.exists():
        if not user.is_authenticated:
            return False
        if not user.groups.filter(id__in=item.groups.values_list('id', flat=True)).exists():
            return False

    if item.permissions.exists():
        if not user.is_authenticated:
            return False
        perms = item.permissions.values_list('content_type__app_label', 'codename')
        perm_strings = [f"{app_label}.{codename}" for app_label, codename in perms]
        if not user.has_perms(perm_strings):
            return False

    return item.is_active

def build_menu_tree(menu_slug, user):
    try:
        menu = Menu.objects.get(slug=menu_slug)
    except Menu.DoesNotExist:
        return []

    items = (MenuItem.objects
             .filter(menu=menu)
             .select_related('parent')
             .prefetch_related('children', 'groups', 'permissions'))

    # Filtra por permisos/visibilidad
    items = [i for i in items if _user_can_see(i, user)]

    # Index por padre
    by_parent = {}
    for i in items:
        by_parent.setdefault(i.parent_id, []).append(i)

    # Orden por 'order'
    for lst in by_parent.values():
        lst.sort(key=lambda x: (x.order, x.id))

    # Construye árbol
    def recurse(parent_id=None):
        result = []
        for i in by_parent.get(parent_id, []):
            result.append({
                "obj": i,
                "children": recurse(i.id)
            })
        return result

    return recurse(None)

def navigation(request):
    # cambia "main" si usas otro slug
    return {
        "main_menu": build_menu_tree("main", request.user)
    }
