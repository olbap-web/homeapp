from django import template
register = template.Library()

@register.inclusion_tag("navigation/menu.html", takes_context=True)
def render_menu(context, tree):
    return {"tree": tree, "request": context.get("request")}
