
from datetime import datetime, time

from django.db.models import Q
from django.utils.dateparse import parse_date
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from accounts.permissions import CaseScopedPermission
from accounts.rbac import is_admin, assigned_case_ids, is_investigator
from rest_framework.decorators import api_view
from accounts.permissions import AdminOnly
from django.contrib.auth.models import User
from .models import Case
from .serializers import CaseSerializer


class CaseViewSet(viewsets.ModelViewSet):
    queryset = Case.objects.all()
    serializer_class = CaseSerializer
    permission_classes = [CaseScopedPermission]

    def perform_create(self, serializer):
        case = serializer.save()
        if is_investigator(self.request.user):
            case.investigator_users.add(self.request.user)
        from audit.services import audit_event
        audit_event(self.request, "case_created", "success", f"Case {case.case_number} created.", case=case)

    def perform_update(self, serializer):
        case = serializer.save()
        from audit.services import audit_event
        audit_event(self.request, "case_updated", "success", f"Case {case.case_number} updated.", case=case)

    def perform_destroy(self, instance):
        from audit.services import audit_event
        audit_event(self.request, "case_deleted", "success", f"Case {instance.case_number} deleted.", details={"case_number": instance.case_number})
        instance.delete()

    def get_queryset(self):
        queryset = super().get_queryset()
        if not is_admin(self.request.user):
            assigned_ids = assigned_case_ids(self.request.user)
            queryset = queryset.filter(pk__in=assigned_ids)
        params = self.request.query_params

        search = params.get("search", "").strip()
        case_status = params.get("status", "").strip()
        investigator = params.get("investigator", "").strip()
        start_date = params.get("start_date", "").strip()
        end_date = params.get("end_date", "").strip()

        if search:
            queryset = queryset.filter(
                Q(case_number__icontains=search)
                | Q(title__icontains=search)
                | Q(investigator_name__icontains=search)
            )

        if case_status:
            actual_status = "in_progress" if case_status.lower() == "pending" else case_status.lower()
            if actual_status not in {choice[0] for choice in Case.STATUS_CHOICES}:
                raise ValidationError({"status": "Invalid status filter."})
            queryset = queryset.filter(status=actual_status)

        if investigator:
            queryset = queryset.filter(investigator_name=investigator)

        start = parse_date(start_date) if start_date else None
        end = parse_date(end_date) if end_date else None
        if start_date and start is None:
            raise ValidationError({"start_date": "Enter a valid start date."})
        if end_date and end is None:
            raise ValidationError({"end_date": "Enter a valid end date."})
        if start and end and end < start:
            raise ValidationError({"date_range": "End date cannot be earlier than start date."})
        if start:
            start_datetime = timezone.make_aware(datetime.combine(start, time.min))
            queryset = queryset.filter(created_at__gte=start_datetime)
        if end:
            end_datetime = timezone.make_aware(datetime.combine(end, time.max))
            queryset = queryset.filter(created_at__lte=end_datetime)

        return queryset

    @action(detail=False, methods=["get"])
    def investigators(self, request):
        names = (
            Case.objects.exclude(investigator_name="")
            .order_by("investigator_name")
            .values_list("investigator_name", flat=True)
            .distinct()
        )
        return Response(list(names))


@api_view(["GET", "PUT"])
def assign_case_users(request, case_id):
    if not AdminOnly().has_permission(request, None):
        return Response({"detail": "Admin permission required."}, status=403)
    try:
        case = Case.objects.get(pk=case_id)
    except Case.DoesNotExist:
        return Response({"detail": "Case not found."}, status=404)
    if request.method == "GET":
        return Response({
            "investigator_users": list(case.investigator_users.values_list("id", flat=True)),
            "viewer_users": list(case.viewer_users.values_list("id", flat=True)),
        })
    investigator_ids = request.data.get("investigator_users", [])
    viewer_ids = request.data.get("viewer_users", [])
    investigator_ids = {int(value) for value in investigator_ids}
    viewer_ids = {int(value) for value in viewer_ids}
    if investigator_ids & viewer_ids:
        return Response({"detail": "A user cannot be investigator and viewer on the same case."}, status=400)
    investigators = User.objects.filter(pk__in=investigator_ids)
    viewers = User.objects.filter(pk__in=viewer_ids)
    if investigators.count() != len(investigator_ids) or viewers.count() != len(viewer_ids):
        return Response({"detail": "One or more assigned users do not exist."}, status=400)
    case.investigator_users.set(investigators)
    case.viewer_users.set(viewers)
    from audit.services import audit_event
    audit_event(
        request,
        "case_assignment_updated",
        "success",
        f"Assignments updated for case {case.case_number}.",
        case=case,
        details={"investigator_users": sorted(investigator_ids), "viewer_users": sorted(viewer_ids)},
    )
    return Response({
        "investigator_users": list(case.investigator_users.values_list("id", flat=True)),
        "viewer_users": list(case.viewer_users.values_list("id", flat=True)),
    })
