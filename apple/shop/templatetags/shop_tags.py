from django import template

register = template.Library()

@register.filter
def index(indexable, i):
    """
    Returns the item at the specified index from an indexable object (e.g., list).
    """
    try:
        return indexable[i]
    except (IndexError, TypeError):
        return 0

@register.filter
def mul(value, arg):
    """
    Multiplies the value by the argument.
    """
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0