from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from .models import AuditLog


class AuditApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(username="auditor", password="test-password", email="auditor@example.com")
        self.client.force_authenticate(user=self.user)

    def test_audit_pagination_filter_and_export(self):
        for index in range(30):
            AuditLog.objects.create(
                user=self.user,
                action="timeline_created",
                description=f"Event {index}",
                outcome="success",
            )
        response = self.client.get("/api/audit/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 25)
        filtered = self.client.get("/api/audit/", {"action": "timeline_created"})
        self.assertEqual(filtered.status_code, 200)
        exported = self.client.get("/api/audit/export/", {"action": "timeline_created"})
        self.assertEqual(exported.status_code, 200)
        self.assertIn("text/csv", exported["Content-Type"])

    def test_chain_verification_and_tamper_detection(self):
        record = AuditLog.objects.create(
            user=self.user,
            action="case_created",
            description="Case created",
            outcome="success",
        )
        response = self.client.get("/api/audit/verify_chain/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["valid"])

        record.description = "Modified"
        record.save(update_fields=["description"])
        response = self.client.get("/api/audit/verify_chain/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["valid"])

    def test_unauthenticated_audit_access_is_forbidden(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/audit/")
        self.assertEqual(response.status_code, 403)
