from django import template

from core.utils import get_language, translate

register = template.Library()


@register.simple_tag(takes_context=True)
def tr(context, key):
    request = context.get("request")
    return translate(key, get_language(request))


@register.filter
def money(value):
    if value in (None, ""):
        value = 0
    return f"{value:,.0f} FCFA".replace(",", " ")


@register.filter
def status_badge(status):
    mapping = {
        "draft": "bg-secondary",
        "pending": "bg-soft-blue",
        "awaiting_quote": "bg-warning-subtle text-warning-emphasis",
        "quoted": "bg-info-subtle text-info-emphasis",
        "confirmed": "bg-primary",
        "in_progress": "bg-soft-blue",
        "completed": "bg-success",
        "cancelled": "bg-danger",
        "paid": "bg-success",
        "approved": "bg-success",
        "rejected": "bg-danger",
        "pending_review": "bg-warning",
    }
    return mapping.get(status, "bg-secondary")


@register.filter
def role_label(role):
    mapping = {
        "artisan": "Artisan",
        "client": "Client",
        "admin": "Administrateur",
    }
    return mapping.get(role, role)
