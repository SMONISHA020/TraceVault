
from django.db import models
from django.conf import settings
from cases.models import Case


class Evidence(models.Model):

    EVIDENCE_TYPES = [
        ('image', 'Image'),
        ('document', 'Document'),
        ('chat', 'Chat Export'),
        ('email', 'Email'),
        ('call_log', 'Call Log'),
        ('other', 'Other'),
    ]

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name='evidence'
    )

    title = models.CharField(max_length=200)

    evidence_type = models.CharField(
        max_length=20,
        choices=EVIDENCE_TYPES
    )

    description = models.TextField(blank=True)

    file = models.FileField(
        upload_to='evidence/',
        blank=True,
        null=True
    )

    file_hash = models.CharField(
        max_length=64,
        blank=True
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)
    original_filename = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveBigIntegerField(null=True, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_evidence",
    )
    integrity_status = models.CharField(
        max_length=20,
        blank=True,
        default="",
    )

    @property
    def stored_file_available(self):
        return bool(self.file and self.file.storage.exists(self.file.name))

    def __str__(self):
        return f"{self.title} - {self.case.case_number}"
