from django import template

register = template.Library()

@register.filter(name='dict_key')
def dict_key(d, key):
    """Retorna el valor de un diccionario para una clave dada."""
    try:
        return d.get(key, 0)
    except (AttributeError, TypeError):
        return 0