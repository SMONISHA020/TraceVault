
import hashlib
import mimetypes
import os
from django.db.models import Q
from django.utils.dateparse import parse_date

from django.http import FileResponse
from rest_framework.exceptions import ValidationError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from accounts.permissions import EvidencePermission
from accounts.rbac import is_admin, assigned_case_ids

from .models import Evidence
from .serializers import EvidenceSerializer


class EvidenceViewSet(viewsets.ModelViewSet):
    queryset = Evidence.objects.all()
    serializer_class = EvidenceSerializer
    permission_classes = [EvidencePermission]

    def get_queryset(self):
        queryset = super().get_queryset()
        if not is_admin(self.request.user):
            assigned_ids = assigned_case_ids(self.request.user)
            queryset = queryset.filter(case_id__in=assigned_ids)
        params = self.request.query_params
        search = params.get("search", "").strip()
        case = params.get("case", "").strip()
        evidence_type = params.get("evidence_type", "").strip()
        upload_date = params.get("upload_date", "").strip()
        filename_search = params.get("filename", "").strip()
        if search:
            queryset = queryset.filter(title__icontains=search)
        if filename_search:
            queryset = queryset.filter(original_filename__icontains=filename_search)
        if case:
            queryset = queryset.filter(case_id=case)
        if evidence_type:
            queryset = queryset.filter(evidence_type=evidence_type)
        if upload_date:
            parsed = parse_date(upload_date)
            if parsed is None:
                raise ValidationError({"upload_date": "Enter a valid date."})
            queryset = queryset.filter(uploaded_at__date=parsed)
        return queryset

    def perform_create(self, serializer):
        self.validate_upload(self.request.FILES)
        upload = self.request.FILES.get("file")
        evidence = serializer.save(uploaded_by=self.request.user)
        if upload:
            evidence.original_filename = os.path.basename(upload.name)
            evidence.file_size = upload.size
        if evidence.file:
            evidence.file_hash = self.calculate_file_hash(evidence)
            evidence.integrity_status = "verified"
            evidence.save(update_fields=["file_hash", "integrity_status", "original_filename", "file_size"])
            self.log_event(evidence, "evidence_uploaded", "upload", "uploaded")

    def perform_update(self, serializer):
        if "file" in self.request.FILES:
            self.validate_upload(self.request.FILES)
        evidence = serializer.save()
        if "file" in self.request.FILES:
            evidence.original_filename = os.path.basename(self.request.FILES["file"].name)
            evidence.file_size = self.request.FILES["file"].size
        if "file" in self.request.FILES and evidence.file:
            evidence.file_hash = self.calculate_file_hash(evidence)
        evidence.save()
        self.log_event(evidence, "metadata_modified", "update", "metadata modified")

    def validate_upload(self, files):
        upload = files.get("file")
        if not upload:
            return
        allowed_extensions = {
            ".jpg", ".jpeg", ".png", ".gif", ".pdf", ".txt", ".csv",
            ".json", ".doc", ".docx", ".xls", ".xlsx", ".zip", ".eml",
        }
        extension = os.path.splitext(upload.name)[1].lower()
        if extension not in allowed_extensions:
            raise ValidationError({"file": "This file type is not allowed."})
        if upload.size > 25 * 1024 * 1024:
            raise ValidationError({"file": "File exceeds the 25 MB limit."})
        allowed_types = {
            "image/jpeg", "image/png", "image/gif", "application/pdf",
            "text/plain", "text/csv", "application/json", "application/eml",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/zip", "application/octet-stream",
        }
        if getattr(upload, "content_type", None) not in allowed_types:
            raise ValidationError({"file": "This file MIME type is not allowed."})
        upload.seek(0)
        signature = upload.read(16)
        upload.seek(0)
        signatures = (
            b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a",
            b"%PDF-", b"PK\x03\x04",
        )
        signature_required = extension in {".jpg", ".jpeg", ".png", ".gif", ".pdf", ".zip", ".docx", ".xlsx"}
        if signature_required and not signature.startswith(signatures):
            raise ValidationError({"file": "File contents do not match the allowed file type."})

    def log_event(self, evidence, action, audit_action, outcome, details=None):
        from audit.models import AuditLog
        AuditLog.objects.create(
            user=self.request.user if self.request.user.is_authenticated else None,
            action=action,
            description=f"Evidence {evidence.id}: {outcome}",
            ip_address=self.request.META.get("REMOTE_ADDR"),
            evidence=evidence,
            outcome=outcome,
            details=details or {},
        )

    def calculate_file_hash(self, evidence):
        """Calculate SHA-256 in small chunks."""

        sha256 = hashlib.sha256()

        with evidence.file.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                sha256.update(chunk)

        return sha256.hexdigest()

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        instance = self.get_object()
        self.log_event(instance, "evidence_accessed", "view", "accessed")
        return response

    @action(detail=True, methods=["post"])
    def backfill_hash(self, request, pk=None):
        evidence = self.get_object()
        if evidence.file_hash:
            return Response({"status": "existing", "hash": evidence.file_hash})
        if not evidence.file:
            evidence.integrity_status = "file_missing"
            evidence.save(update_fields=["integrity_status"])
            return Response({"status": "file_missing", "message": "Stored evidence file cannot be found."})
        if not evidence.file.storage.exists(evidence.file.name):
            evidence.integrity_status = "file_missing"
            evidence.save(update_fields=["integrity_status"])
            return Response({"status": "file_missing", "message": "Stored evidence file cannot be found."})
        evidence.file_hash = self.calculate_file_hash(evidence)
        evidence.integrity_status = "hash_missing_backfilled"
        evidence.save(update_fields=["file_hash", "integrity_status"])
        self.log_event(evidence, "integrity_verified", "update", "hash_backfilled")
        return Response({"status": "hash_backfilled", "hash": evidence.file_hash})

    @action(detail=True, methods=["get"])
    def verify(self, request, pk=None):
        evidence = self.get_object()
        if not evidence.file:
            evidence.integrity_status = "file_missing"
            evidence.save(update_fields=["integrity_status"])
            self.log_event(evidence, "integrity_verified", "view", "file_missing")
            return Response({"status": "file_missing", "message": "Stored evidence file cannot be found."})
        if not evidence.file.storage.exists(evidence.file.name):
            evidence.integrity_status = "file_missing"
            evidence.save(update_fields=["integrity_status"])
            self.log_event(evidence, "integrity_verified", "view", "file_missing")
            return Response({"status": "file_missing", "message": "Stored evidence file cannot be found."})
        if not evidence.file_hash:
            evidence.integrity_status = "hash_missing"
            evidence.save(update_fields=["integrity_status"])
            self.log_event(evidence, "integrity_verified", "view", "hash_missing")
            return Response({"status": "hash_missing", "message": "No original hash is available."})
        current_hash = self.calculate_file_hash(evidence)
        if current_hash == evidence.file_hash:
            evidence.integrity_status = "verified"
            evidence.save(update_fields=["integrity_status"])
            self.log_event(evidence, "integrity_verified", "view", "verified")
            return Response({"status": "verified", "message": "Verified - file is unchanged.", "stored_hash": evidence.file_hash, "current_hash": current_hash})
        evidence.integrity_status = "integrity_failed"
        evidence.save(update_fields=["integrity_status"])
        self.log_event(evidence, "integrity_verified", "view", "integrity_failed")
        return Response({"status": "integrity_failed", "message": "Integrity Failed - file has changed.", "stored_hash": evidence.file_hash, "current_hash": current_hash})

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        evidence = self.get_object()
        if not evidence.file or not evidence.file.storage.exists(evidence.file.name):
            self.log_event(evidence, "evidence_downloaded", "view", "file_missing")
            return Response({"detail": "No evidence file is attached."}, status=404)
        self.log_event(evidence, "evidence_downloaded", "view", "downloaded")
        content_type, _ = mimetypes.guess_type(evidence.file.name)
        safe_name = evidence.original_filename or os.path.basename(evidence.file.name)
        safe_name = os.path.basename(safe_name).replace('"', "")
        response = FileResponse(
            evidence.file.open("rb"),
            as_attachment=True,
            filename=safe_name,
            content_type=content_type or "application/octet-stream",
        )
        return response
