from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from django.core.exceptions import ValidationError

from .models import Case


@receiver(m2m_changed, sender=Case.investigator_users.through)
def prevent_viewer_investigator_conflict(sender, instance, action, reverse, pk_set, **kwargs):
    if action != "pre_add" or not pk_set:
        return
    if reverse:
        cases = instance.viewer_users.all()
        conflict = any(case.viewer_users.filter(pk__in=pk_set).exists() for case in cases)
        if conflict:
            raise ValidationError("A user cannot be assigned as both investigator and viewer on the same case.")
    else:
        if instance.viewer_users.filter(pk__in=pk_set).exists():
            raise ValidationError("A user cannot be assigned as both investigator and viewer on the same case.")


@receiver(m2m_changed, sender=Case.viewer_users.through)
def prevent_investigator_viewer_conflict(sender, instance, action, reverse, pk_set, **kwargs):
    if action != "pre_add" or not pk_set:
        return
    if reverse:
        cases = instance.investigator_users.all()
        conflict = any(case.investigator_users.filter(pk__in=pk_set).exists() for case in cases)
        if conflict:
            raise ValidationError("A user cannot be assigned as both investigator and viewer on the same case.")
    else:
        if instance.investigator_users.filter(pk__in=pk_set).exists():
            raise ValidationError("A user cannot be assigned as both investigator and viewer on the same case.")
