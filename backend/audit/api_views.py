
import csv
from datetime import datetime
from django.db.models import Q
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework import viewsets
from rest_framework.pagination import PageNumberPagination
from .models import AuditLog
from .serializers import AuditLogSerializer
from accounts.permissions import HasTraceVaultRole
from accounts.rbac import is_admin, assigned_case_ids


class AuditPagination(PageNumberPagination):
    page_size = 25


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all().select_related("user", "case", "evidence", "timeline_event")
    serializer_class = AuditLogSerializer
    pagination_class = AuditPagination
    permission_classes = [HasTraceVaultRole]

    def get_filtered_queryset(self):
        queryset = super().get_queryset()
        if not is_admin(self.request.user):
            assigned_ids = assigned_case_ids(self.request.user)
            queryset = queryset.filter(
                Q(case_id__in=assigned_ids)
                | Q(evidence__case_id__in=assigned_ids)
                | Q(timeline_event__case_id__in=assigned_ids)
            )
        params = self.request.query_params
        username = params.get("username", "").strip()
        action = params.get("action", "").strip()
        category = params.get("category", "").strip()
        outcome = params.get("outcome", "").strip()
        case = params.get("case", "").strip()
        evidence = params.get("evidence", "").strip()
        start_date = params.get("start_date", "").strip()
        end_date = params.get("end_date", "").strip()
        search = params.get("search", "").strip()

        if username:
            queryset = queryset.filter(user__username__icontains=username)
        if action:
            queryset = queryset.filter(action=action)
        if category:
            prefixes = {
                "case": ("case_",),
                "evidence": ("evidence_", "integrity_", "metadata_", "upload"),
                "timeline": ("timeline_",),
                "auth": ("login_", "logout"),
            }
            prefix_tuple = prefixes.get(category)
            if not prefix_tuple:
                raise ValidationError({"category": "Invalid activity category."})
            category_filter = Q()
            for prefix in prefix_tuple:
                category_filter |= Q(action__startswith=prefix)
            queryset = queryset.filter(category_filter)
        if outcome:
            queryset = queryset.filter(outcome__iexact=outcome)
        if case:
            queryset = queryset.filter(
                Q(case_id=case)
                | Q(evidence__case_id=case)
                | Q(timeline_event__case_id=case)
            )
        if evidence:
            queryset = queryset.filter(
                Q(evidence_id=evidence) | Q(timeline_event__evidence_id=evidence)
            )
        if start_date:
            parsed = parse_date(start_date)
            if parsed is None:
                raise ValidationError({"start_date": "Enter a valid start date."})
            queryset = queryset.filter(timestamp__date__gte=parsed)
        if end_date:
            parsed = parse_date(end_date)
            if parsed is None:
                raise ValidationError({"end_date": "Enter a valid end date."})
            queryset = queryset.filter(timestamp__date__lte=parsed)
        if start_date and end_date and parse_date(start_date) > parse_date(end_date):
            raise ValidationError({"date_range": "End date cannot be earlier than start date."})
        if search:
            queryset = queryset.filter(
                Q(description__icontains=search)
                | Q(action__icontains=search)
                | Q(user__username__icontains=search)
            )
        return queryset

    def get_queryset(self):
        return self.get_filtered_queryset()

    @action(detail=False, methods=["get"])
    def stats(self, request):
        queryset = self.get_filtered_queryset()
        evidence_actions = ("evidence_", "integrity_", "metadata_", "upload")
        evidence_q = Q()
        for prefix in evidence_actions:
            evidence_q |= Q(action__startswith=prefix)
        return Response({
            "total": queryset.count(),
            "successful": queryset.filter(outcome__iexact="success").count(),
            "failed": queryset.exclude(outcome__in=["", "success"]).count(),
            "evidence": queryset.filter(evidence_q).count(),
            "case": queryset.filter(action__startswith="case_").count(),
            "timeline": queryset.filter(action__startswith="timeline_").count(),
        })

    @action(detail=False, methods=["get"])
    def verify_chain(self, request):
        records = list(AuditLog.objects.order_by("timestamp", "id"))
        previous = "0" * 64
        altered = []
        for record in records:
            if not record.chain_hash:
                altered.append(record.id)
                continue
            if record.previous_hash != previous:
                altered.append(record.id)
            calculated = __import__("hashlib").sha256(
                (record.previous_hash + "|" + record.canonical_payload()).encode("utf-8")
            ).hexdigest()
            if calculated != record.chain_hash:
                altered.append(record.id)
            previous = record.chain_hash
        return Response({"valid": not altered, "altered_record_ids": altered, "checked": len(records)})

    @action(detail=False, methods=["get"])
    def export(self, request):
        queryset = self.get_filtered_queryset().order_by("-timestamp")
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="tracevault-audit.csv"'
        writer = csv.writer(response)
        writer.writerow(["Timestamp", "Action", "Username", "Outcome", "Description", "Case", "Evidence", "Timeline Event"])
        for log in queryset:
            values = [
                log.timestamp.isoformat(),
                log.action,
                log.user.username if log.user else "",
                log.outcome,
                log.description,
                log.case_id or "",
                log.evidence_id or "",
                log.timeline_event_id or "",
            ]
            writer.writerow([self.safe_csv(value) for value in values])
        return response

    @staticmethod
    def safe_csv(value):
        text = "" if value is None else str(value)
        if text.startswith(("=", "+", "-", "@", "\t", "\r")):
            return "'" + text
        return text
