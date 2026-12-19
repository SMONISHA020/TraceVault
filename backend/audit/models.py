
from django.db import models
from django.contrib.auth.models import User
import hashlib
import json


GENESIS_HASH = "0" * 64


class AuditLog(models.Model):

    ACTION_CHOICES = [
        ('create', 'Created'),
        ('update', 'Updated'),
        ('delete', 'Deleted'),
        ('upload', 'Uploaded'),
        ('view', 'Viewed'),
        ('evidence_uploaded', 'Evidence Uploaded'),
        ('evidence_accessed', 'Evidence Accessed'),
        ('evidence_downloaded', 'Evidence Downloaded'),
        ('integrity_verified', 'Integrity Verified'),
        ('evidence_transferred', 'Evidence Transferred'),
        ('metadata_modified', 'Metadata Modified'),
        ('timeline_created', 'Timeline Event Created'),
        ('timeline_updated', 'Timeline Event Updated'),
        ('timeline_deleted', 'Timeline Event Deleted'),
        ('timeline_accessed', 'Timeline Event Accessed'),
        ('login_success', 'Login Success'),
        ('login_failure', 'Login Failure'),
        ('logout', 'Logout'),
        ('case_created', 'Case Created'),
        ('case_updated', 'Case Updated'),
        ('case_deleted', 'Case Deleted'),
        ('report_generated', 'Investigation Report Generated'),
        ('report_downloaded', 'Investigation Report Downloaded'),
        ('user_created', 'User Created'),
        ('user_updated', 'User Updated'),
        ('case_assignment_updated', 'Case Assignment Updated'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    action = models.CharField(
        max_length=50,
        choices=ACTION_CHOICES
    )

    description = models.TextField()

    timestamp = models.DateTimeField(auto_now_add=True)

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True
    )
    evidence = models.ForeignKey(
        'evidence.Evidence',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    timeline_event = models.ForeignKey(
        'timeline.TimelineEvent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    case = models.ForeignKey(
        'cases.Case',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    outcome = models.CharField(max_length=50, blank=True)
    details = models.JSONField(default=dict, blank=True)
    previous_hash = models.CharField(max_length=64, blank=True)
    chain_hash = models.CharField(max_length=64, blank=True)

    def canonical_payload(self):
        payload = {
            "id": self.id,
            "user_id": self.user_id,
            "action": self.action,
            "description": self.description,
            "timestamp": self.timestamp.isoformat() if self.timestamp else "",
            "ip_address": self.ip_address or "",
            "case_id": self.case_id,
            "evidence_id": self.evidence_id,
            "timeline_event_id": self.timeline_event_id,
            "outcome": self.outcome,
            "details": self.details or {},
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)

    def save(self, *args, **kwargs):
        if not self.chain_hash:
            latest = type(self).objects.exclude(chain_hash="").order_by("timestamp", "id").last()
            self.previous_hash = latest.chain_hash if latest else GENESIS_HASH
            super().save(*args, **kwargs)
            self.chain_hash = hashlib.sha256(
                (self.previous_hash + "|" + self.canonical_payload()).encode("utf-8")
            ).hexdigest()
            super().save(update_fields=["chain_hash"])
            return
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.action} - {self.timestamp}"
