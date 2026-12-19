import hashlib
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from cases.models import Case
from accounts.models import UserProfile
from .models import Evidence


class EvidenceApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(username="analyst", password="test-password", email="analyst@example.com")
        self.client.force_authenticate(user=self.user)
        self.case = Case.objects.create(
            case_number="EV-001",
            title="Evidence test",
            investigator_name="Analyst",
        )
        self.media_dir = tempfile.TemporaryDirectory()
        self.override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.override.enable()

    def tearDown(self):
        self.override.disable()
        self.media_dir.cleanup()

    def test_upload_and_verify_hash(self):
        content = b"tracevault evidence"
        upload = SimpleUploadedFile("sample.txt", content, content_type="text/plain")
        response = self.client.post(
            "/api/evidence/",
            {
                "case": self.case.id,
                "title": "Sample",
                "evidence_type": "document",
                "file": upload,
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 201)
        evidence = Evidence.objects.get()
        self.assertEqual(
            evidence.file_hash,
            hashlib.sha256(content).hexdigest(),
        )
        verify = self.client.get(f"/api/evidence/{evidence.id}/verify/")
        self.assertEqual(verify.status_code, 200)
        self.assertEqual(verify.data["status"], "verified")

    def test_unauthenticated_evidence_is_forbidden(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/evidence/")
        self.assertEqual(response.status_code, 403)

    def test_viewer_cannot_backfill_hash(self):
        viewer = User.objects.create_user(username="viewer", password="test-password")
        profile = viewer.tracevault_profile
        profile.role = UserProfile.ROLE_VIEWER
        profile.save(update_fields=["role"])
        evidence = Evidence.objects.create(
            case=self.case,
            title="Missing hash",
            evidence_type="document",
        )
        evidence.file.save(
            "missing-hash.txt",
            SimpleUploadedFile("missing-hash.txt", b"sample", content_type="text/plain"),
        )
        evidence.save()
        self.case.viewer_users.add(viewer)
        self.client.force_authenticate(user=viewer)
        response = self.client.post(f"/api/evidence/{evidence.id}/backfill_hash/")
        self.assertEqual(response.status_code, 403)

    def test_investigator_can_backfill_hash(self):
        investigator = User.objects.create_user(username="investigator", password="test-password")
        profile = investigator.tracevault_profile
        profile.role = UserProfile.ROLE_INVESTIGATOR
        profile.save(update_fields=["role"])
        evidence = Evidence.objects.create(
            case=self.case,
            title="Missing hash",
            evidence_type="document",
        )
        evidence.file.save(
            "missing-hash.txt",
            SimpleUploadedFile("missing-hash.txt", b"sample", content_type="text/plain"),
        )
        evidence.save()
        evidence.file_hash = ""
        evidence.save(update_fields=["file_hash"])
        self.case.investigator_users.add(investigator)
        self.client.force_authenticate(user=investigator)
        response = self.client.post(f"/api/evidence/{evidence.id}/backfill_hash/")
        self.assertEqual(response.status_code, 200)
        evidence.refresh_from_db()
        self.assertTrue(evidence.file_hash)

    def test_missing_hash_backfill_and_integrity_states(self):
        evidence = Evidence.objects.create(
            case=self.case,
            title="Existing",
            evidence_type="document",
        )
        evidence.file.save(
            "existing.txt",
            SimpleUploadedFile("existing.txt", b"original", content_type="text/plain"),
        )
        evidence.file_hash = ""
        evidence.original_filename = "existing.txt"
        evidence.save()

        response = self.client.post(f"/api/evidence/{evidence.id}/backfill_hash/")
        self.assertEqual(response.status_code, 200)
        evidence.refresh_from_db()
        self.assertTrue(evidence.file_hash)

        with evidence.file.open("wb") as stored_file:
            stored_file.write(b"modified")
        response = self.client.get(f"/api/evidence/{evidence.id}/verify/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "integrity_failed")

    def test_missing_file_and_download_audit(self):
        evidence = Evidence.objects.create(
            case=self.case,
            title="Missing",
            evidence_type="document",
        )
        response = self.client.get(f"/api/evidence/{evidence.id}/verify/")
        self.assertEqual(response.data["status"], "file_missing")

        evidence.file.save(
            "download.txt",
            SimpleUploadedFile("download.txt", b"download", content_type="text/plain"),
        )
        evidence.original_filename = "download.txt"
        evidence.save()
        response = self.client.get(f"/api/evidence/{evidence.id}/download/")
        self.assertEqual(response.status_code, 200)
        response.close()
        from audit.models import AuditLog
        self.assertTrue(AuditLog.objects.filter(evidence=evidence, action="evidence_downloaded").exists())

    def test_filter_by_title_filename_case_type_and_date(self):
        evidence = Evidence.objects.create(
            case=self.case,
            title="Filterable evidence",
            evidence_type="document",
            original_filename="filter-name.txt",
        )
        evidence.file.save(
            "filter-name.txt",
            SimpleUploadedFile("filter-name.txt", b"filter", content_type="text/plain"),
        )
        evidence.save()

        for params in (
            {"search": "Filterable"},
            {"filename": "filter-name"},
            {"case": str(self.case.id)},
            {"evidence_type": "document"},
        ):
            with self.subTest(params=params):
                response = self.client.get("/api/evidence/", params)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(any(item["id"] == evidence.id for item in response.data))
