from django import template
from django.utils.safestring import mark_safe
import math

register = template.Library()


@register.filter(name='currency_format')
def currency_format(value):
    """
    Transforme un grand nombre en un format abrégé ($10K, $4.5M, $1.2B, etc.).
    """
    try:
        value = float(value)
    except (ValueError, TypeError):
        return value

    if value >= 1_000_000_000_000:
        # Trillions
        return mark_safe(f"${value / 1_000_000_000_000:.1f} T")
    elif value >= 1_000_000_000:
        # Billions
        return mark_safe(f"${value / 1_000_000_000:.1f} B")
    elif value >= 1_000_000:
        # Millions
        return mark_safe(f"${value / 1_000_000:.1f} M")
    elif value >= 10_000:
        # Milliers
        return mark_safe(f"${value / 1_000:.1f} K")
    else:
        # Moins de 10 000
        return mark_safe(f"${value:.2f}")