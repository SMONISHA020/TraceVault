
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import ValidationError
from rest_framework import viewsets
from accounts.permissions import CaseScopedPermission
from accounts.rbac import is_admin, assigned_case_ids
from .models import TimelineEvent
from .serializers import TimelineEventSerializer


class TimelineEventViewSet(viewsets.ModelViewSet):
    queryset = TimelineEvent.objects.all()
    serializer_class = TimelineEventSerializer
    permission_classes = [CaseScopedPermission]

    def get_queryset(self):
        queryset = super().get_queryset()
        if not is_admin(self.request.user):
            assigned_ids = assigned_case_ids(self.request.user)
            queryset = queryset.filter(case_id__in=assigned_ids)
        params = self.request.query_params
        search_title = params.get("title", "").strip()
        search_description = params.get("description", "").strip()
        search_source = params.get("source", "").strip()
        case = params.get("case", "").strip()
        evidence = params.get("evidence", "").strip()
        category = params.get("category", "").strip()
        start = params.get("start", "").strip()
        end = params.get("end", "").strip()

        if search_title:
            queryset = queryset.filter(title__icontains=search_title)
        if search_description:
            queryset = queryset.filter(description__icontains=search_description)
        if search_source:
            queryset = queryset.filter(source__icontains=search_source)
        if case:
            queryset = queryset.filter(case_id=case)
        if evidence:
            queryset = queryset.filter(evidence_id=evidence)
        if category:
            valid_categories = {choice[0] for choice in TimelineEvent.CATEGORY_CHOICES}
            if category not in valid_categories:
                raise ValidationError({"category": "Invalid event category."})
            queryset = queryset.filter(category=category)
        if start:
            start_dt = parse_datetime(start)
            if start_dt is None:
                raise ValidationError({"start": "Enter a valid start date and time."})
            queryset = queryset.filter(event_timestamp__gte=start_dt)
        if end:
            end_dt = parse_datetime(end)
            if end_dt is None:
                raise ValidationError({"end": "Enter a valid end date and time."})
            queryset = queryset.filter(event_timestamp__lte=end_dt)
        if start and end and parse_datetime(start) > parse_datetime(end):
            raise ValidationError({"date_range": "End date cannot be earlier than start date."})
        return queryset

    def log_event(self, event, action, outcome):
        from audit.models import AuditLog
        AuditLog.objects.create(
            user=self.request.user if self.request.user.is_authenticated else None,
            action=action,
            description=f"Timeline event {event.id}: {event.title}",
            ip_address=self.request.META.get("REMOTE_ADDR"),
            evidence=event.evidence,
            timeline_event=event,
            outcome=outcome,
            details={
                "event_id": event.id,
                "title": event.title,
                "case_id": event.case_id,
                "evidence_id": event.evidence_id,
            },
        )

    def perform_create(self, serializer):
        event = serializer.save()
        self.log_event(event, "timeline_created", "created")

    def perform_update(self, serializer):
        event = serializer.save()
        self.log_event(event, "timeline_updated", "updated")

    def perform_destroy(self, instance):
        event_id = instance.id
        self.log_event(instance, "timeline_deleted", "deleted")
        instance.delete()
