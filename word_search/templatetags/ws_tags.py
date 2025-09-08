from django import template
register = template.Library()

@register.filter
def enumerate0(seq):
    return list(enumerate(seq))

@register.filter
def chars(s):
    return list(enumerate(list(s)))
