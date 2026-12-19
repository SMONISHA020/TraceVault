import re
import uuid

from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from audit.models import AuditLog
from audit.services import audit_event
from cases.models import Case
from evidence.models import Evidence
from timeline.models import TimelineEvent
from .pdf import build_pdf
from accounts.rbac import can_access_case


@api_view(["POST"])
def generate_report(request):
    case_id = request.data.get("case")
    report_title = str(request.data.get("report_title", "")).strip()
    if not case_id:
        return Response({"case": "A case is required."}, status=status.HTTP_400_BAD_REQUEST)
    if not report_title:
        return Response({"report_title": "Report title is required."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        case = Case.objects.get(pk=case_id)
    except (Case.DoesNotExist, TypeError, ValueError):
        return Response({"case": "Invalid case ID."}, status=status.HTTP_404_NOT_FOUND)
    if not can_access_case(request.user, case):
        return Response({"detail": "You do not have permission to access this case."}, status=status.HTTP_403_FORBIDDEN)
    if not (request.user.is_superuser or getattr(getattr(request.user, "tracevault_profile", None), "role", "") in {"admin", "investigator"}):
        return Response({"detail": "Viewers cannot generate reports."}, status=status.HTTP_403_FORBIDDEN)

    investigator_name = str(request.data.get("investigator_name", "")).strip()
    if not investigator_name:
        investigator_name = case.investigator_name

    payload = {
        "report_title": report_title[:300],
        "investigator_name": investigator_name[:200],
        "period_start": str(request.data.get("period_start", "")).strip()[:40],
        "period_end": str(request.data.get("period_end", "")).strip()[:40],
        "summary": str(request.data.get("summary", ""))[:10000],
        "findings": str(request.data.get("findings", ""))[:10000],
        "conclusion": str(request.data.get("conclusion", ""))[:10000],
        "generating_user": request.user.get_full_name() or request.user.username,
    }
    evidence_items = list(Evidence.objects.filter(case=case).order_by("id"))
    evidence_ids = [item.id for item in evidence_items]
    timeline_events = list(TimelineEvent.objects.filter(case=case).order_by("event_timestamp"))
    audit_logs = list(
        AuditLog.objects.filter(
            case=case
        ).order_by("-timestamp")
    )
    audit_logs.extend(
        AuditLog.objects.filter(evidence_id__in=evidence_ids).exclude(id__in=[log.id for log in audit_logs]).order_by("-timestamp")
    )
    audit_logs.extend(
        AuditLog.objects.filter(timeline_event__case=case).exclude(id__in=[log.id for log in audit_logs]).order_by("-timestamp")
    )

    report_reference = f"TV-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"
    try:
        pdf_bytes = build_pdf(
            case,
            evidence_items,
            timeline_events,
            audit_logs,
            payload,
            report_reference,
        )
    except Exception:
        return Response({"detail": "Unable to generate the report."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    audit_event(
        request,
        "report_generated",
        "success",
        f"Investigation report generated for case {case.case_number}.",
        case=case,
        details={"report_reference": report_reference, "report_title": report_title[:300]},
    )
    filename = re.sub(r"[^A-Za-z0-9._-]+", "-", report_title).strip("-") or "investigation-report"
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename[:100]}-{report_reference}.pdf"'
    return response
