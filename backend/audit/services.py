from .models import AuditLog


def audit_event(request, action, outcome, description, **references):
    return AuditLog.objects.create(
        user=request.user if getattr(request, "user", None) and request.user.is_authenticated else references.pop("user", None),
        action=action,
        outcome=outcome,
        description=description,
        ip_address=request.META.get("REMOTE_ADDR"),
        **references,
    )
