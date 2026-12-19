from django.contrib.auth.models import User
from io import BytesIO
from pypdf import PdfReader
from rest_framework.test import APITestCase

from audit.models import AuditLog
from cases.models import Case
from evidence.models import Evidence
from timeline.models import TimelineEvent


class ReportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(username="reporter", password="test-password", email="reporter@example.com")
        self.client.force_authenticate(user=self.user)
        self.case = Case.objects.create(
            case_number="RPT-001",
            title="Report case",
            description="Report case description",
            investigator_name="Reporter",
        )
        self.other_case = Case.objects.create(
            case_number="RPT-SECRET",
            title="Other case",
            investigator_name="Other",
        )

    def pdf_text(self, content):
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    def test_valid_report_pdf(self):
        evidence = Evidence.objects.create(
            case=self.case,
            title="Report evidence",
            evidence_type="document",
            file_hash="a" * 64,
            integrity_status="verified",
            original_filename="report.txt",
        )
        TimelineEvent.objects.create(
            case=self.case,
            evidence=evidence,
            title="Report timeline",
            event_timestamp="2026-01-01T12:00:00Z",
            category="investigation_activity",
        )
        response = self.client.post(
            "/api/reports/generate/",
            {
                "case": self.case.id,
                "report_title": "Test Investigation Report",
                "investigator_name": "Reporter",
                "findings": "Investigator finding",
                "conclusion": "Investigator conclusion",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertTrue(AuditLog.objects.filter(action="report_generated", case=self.case).exists())

    def test_complete_hash_and_missing_hash_are_reported(self):
        Evidence.objects.create(
            case=self.case,
            title="Hashed evidence",
            evidence_type="document",
            file_hash="0123456789abcdef" * 4,
            integrity_status="verified",
        )
        Evidence.objects.create(
            case=self.case,
            title="Missing hash evidence",
            evidence_type="document",
        )
        response = self.client.post(
            "/api/reports/generate/",
            {
                "case": self.case.id,
                "report_title": "Hash report",
                "investigator_name": "Assigned Investigator",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        text = self.pdf_text(response.content)
        compact = "".join(text.split())
        self.assertIn(("0123456789abcdef" * 4), compact)
        self.assertIn("Hashmissing", compact)

    def test_integrity_result_uses_integrity_action_not_timeline_action(self):
        evidence = Evidence.objects.create(
            case=self.case,
            title="Integrity evidence",
            evidence_type="document",
            file_hash="b" * 64,
            integrity_status="verified",
        )
        AuditLog.objects.create(
            user=self.user,
            action="integrity_verified",
            description="Integrity verified",
            outcome="success",
            evidence=evidence,
            case=self.case,
        )
        AuditLog.objects.create(
            user=self.user,
            action="timeline_deleted",
            description="Timeline deleted",
            outcome="success",
            evidence=evidence,
            case=self.case,
        )
        response = self.client.post(
            "/api/reports/generate/",
            {"case": self.case.id, "report_title": "Integrity report"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        text = self.pdf_text(response.content)
        integrity_section = text[text.find("Integrity Verification"):text.find("Investigation Timeline")]
        self.assertIn("Latest integrity verification: success", integrity_section)
        self.assertNotIn("timeline_deleted", integrity_section)

    def test_report_labels_authenticated_user_and_assigned_investigator_separately(self):
        response = self.client.post(
            "/api/reports/generate/",
            {"case": self.case.id, "report_title": "Labels report"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        text = self.pdf_text(response.content)
        self.assertIn("Report generated by: reporter", text)
        self.assertIn("Assigned case investigator: Reporter", text)

    def test_long_text_and_many_events_do_not_fail_pdf_generation(self):
        evidence = Evidence.objects.create(
            case=self.case,
            title="Long evidence " + ("x" * 150),
            evidence_type="document",
            file_hash="c" * 64,
        )
        for index in range(12):
            TimelineEvent.objects.create(
                case=self.case,
                evidence=evidence,
                title=f"Long timeline title {index} " + ("x" * 180),
                description="Long description " + ("d" * 400),
                event_timestamp=f"2026-01-{index + 1:02d}T12:00:00Z",
                category="investigation_activity",
            )
        response = self.client.post(
            "/api/reports/generate/",
            {"case": self.case.id, "report_title": "Long report"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        reader = PdfReader(BytesIO(response.content))
        self.assertGreater(len(reader.pages), 4)

    def test_invalid_and_missing_case(self):
        response = self.client.post(
            "/api/reports/generate/",
            {"case": 999999, "report_title": "Invalid"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        response = self.client.post("/api/reports/generate/", {"report_title": "Invalid"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_unauthenticated_report_access(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            "/api/reports/generate/",
            {"case": self.case.id, "report_title": "Unauthorized"},
            format="json",
        )
        self.assertIn(response.status_code, (403, 401))
