from django import template

register = template.Library()

RISK_TEXT = {"low": "Low", "medium": "Medium", "high": "High"}


@register.inclusion_tag("partials/risk_badge.html")
def risk_badge(level, size=""):
    level = (level or "").lower() or None
    return {"level": level, "text": RISK_TEXT.get(level, "No prediction"), "size": size}


@register.filter
def pfmt(value, param):
    """Format a value with the parameter's decimals."""
    if value is None or value == "":
        return "—"
    return param.fmt(float(value))


@register.filter
def get(mapping, key):
    try:
        return mapping.get(key) if hasattr(mapping, "get") else mapping[key]
    except (KeyError, IndexError, TypeError):
        return None


@register.filter
def pct(value, digits=0):
    if value is None:
        return "—"
    return f"{float(value) * 100:.{int(digits)}f}%"


@register.filter
def num(value, digits=3):
    if value is None:
        return "—"
    return f"{float(value):.{int(digits)}f}"


@register.simple_tag
def risk_label(level):
    return RISK_TEXT.get((level or "").lower(), "—")


@register.filter
def level(prediction, classifier):
    return prediction.level_for(classifier)
