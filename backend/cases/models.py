
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


class Case(models.Model):

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('closed', 'Closed'),
    ]

    case_number = models.CharField(max_length=30, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    investigator_name = models.CharField(max_length=100)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='open'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    investigator_users = models.ManyToManyField(
        User,
        blank=True,
        related_name="assigned_investigation_cases",
    )
    viewer_users = models.ManyToManyField(
        User,
        blank=True,
        related_name="viewable_investigation_cases",
    )

    def clean(self):
        super().clean()
        if self.pk:
            conflicts = self.investigator_users.filter(
                pk__in=self.viewer_users.values_list("pk", flat=True)
            )
            if conflicts.exists():
                raise ValidationError(
                    "A user cannot be assigned as both investigator and viewer on the same case."
                )

    def __str__(self):
        return f"{self.case_number} - {self.title}"