
from django.db import models
from cases.models import Case
from evidence.models import Evidence


class TimelineEvent(models.Model):
    CATEGORY_CHOICES = [
        ('evidence_collection', 'Evidence Collection'),
        ('evidence_upload', 'Evidence Upload'),
        ('evidence_examination', 'Evidence Examination'),
        ('evidence_verification', 'Evidence Verification'),
        ('communication', 'Communication'),
        ('investigation_activity', 'Investigation Activity'),
        ('other', 'Other'),
    ]

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name='timeline_events'
    )

    evidence = models.ForeignKey(
        Evidence,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='timeline_events'
    )

    title = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    event_timestamp = models.DateTimeField()

    source = models.CharField(
        max_length=100,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default='other',
    )

    def __str__(self):
        return f"{self.title} - {self.event_timestamp}"

    class Meta:
        ordering = ['event_timestamp']
