from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from cases.models import Case
from evidence.models import Evidence
from .models import TimelineEvent
from audit.models import AuditLog


class TimelineApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(username="analyst", password="test-password", email="analyst@example.com")
        self.client.force_authenticate(user=self.user)
        self.case = Case.objects.create(
            case_number="TL-001",
            title="Timeline test",
            investigator_name="Analyst",
        )

    def test_timeline_create_and_dashboard_sources(self):
        response = self.client.post(
            "/api/timeline/",
            {
                "case": self.case.id,
                "title": "Event",
                "description": "Timeline event",
                "event_timestamp": "2026-01-01T12:00:00Z",
                "category": "investigation_activity",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.client.get("/api/cases/").status_code, 200)
        self.assertEqual(self.client.get("/api/evidence/").status_code, 200)
        self.assertEqual(self.client.get("/api/timeline/").status_code, 200)
        self.assertEqual(self.client.get("/api/audit/").status_code, 200)

    def test_timeline_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get("/api/timeline/").status_code, 403)

    def test_timeline_crud_filters_and_audit(self):
        evidence = Evidence.objects.create(
            case=self.case,
            title="Linked evidence",
            evidence_type="document",
        )
        response = self.client.post(
            "/api/timeline/",
            {
                "case": self.case.id,
                "evidence": evidence.id,
                "title": "Evidence examination",
                "description": "Examined the linked item",
                "event_timestamp": "2026-02-01T10:00:00Z",
                "source": "Lab notes",
                "category": "evidence_examination",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        event = TimelineEvent.objects.get()
        self.assertTrue(AuditLog.objects.filter(action="timeline_created", timeline_event=event).exists())

        response = self.client.patch(
            f"/api/timeline/{event.id}/",
            {"title": "Updated examination"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(AuditLog.objects.filter(action="timeline_updated", timeline_event=event).exists())

        response = self.client.get(
            "/api/timeline/",
            {"title": "Updated", "case": self.case.id, "category": "evidence_examination"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        response = self.client.delete(f"/api/timeline/{event.id}/")
        self.assertEqual(response.status_code, 204)
        self.assertTrue(AuditLog.objects.filter(action="timeline_deleted", outcome="deleted").exists())

    def test_evidence_must_belong_to_selected_case(self):
        other_case = Case.objects.create(
            case_number="TL-002",
            title="Other case",
            investigator_name="Analyst",
        )
        evidence = Evidence.objects.create(
            case=other_case,
            title="Other evidence",
            evidence_type="document",
        )
        response = self.client.post(
            "/api/timeline/",
            {
                "case": self.case.id,
                "evidence": evidence.id,
                "title": "Invalid relationship",
                "event_timestamp": "2026-02-01T10:00:00Z",
                "category": "other",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
