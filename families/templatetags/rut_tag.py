import re
from django import template

register = template.Library()


@register.filter(name="formato_rut")
def formato_rut(value):
    """Formatea un RUT limpio (ej: 123456785 -> 12.345.678-5)."""
    if not value:
        return ""

    limpio = re.sub(r"[^0-9kK]", "", str(value)).upper()
    if len(limpio) < 2:
        return str(value)

    cuerpo = limpio[:-1]
    dv = limpio[-1]

    # Inserta puntos cada 3 dígitos desde la derecha
    cuerpo_formateado = re.sub(r"\B(?=(\d{3})+(?!\d))", ".", cuerpo)
    return f"{cuerpo_formateado}-{dv}"