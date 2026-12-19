from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
import tempfile


class SessionAuthenticationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="analyst",
            password="TraceVault-Test-Password!",
        )

    def test_login_logout_and_me(self):
        self.client.get("/api/auth/csrf/")
        csrf_token = self.client.cookies["csrftoken"].value
        response = self.client.post(
            "/api/auth/login/",
            {"username": "analyst", "password": "TraceVault-Test-Password!"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)

        response = self.client.post(
            "/api/auth/logout/",
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_login_requires_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        response = client.post(
            "/api/auth/login/",
            {"username": "analyst", "password": "TraceVault-Test-Password!"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_login(self):
        self.client.get("/api/auth/csrf/")
        csrf_token = self.client.cookies["csrftoken"].value
        response = self.client.post(
            "/api/auth/login/",
            {"username": "analyst", "password": "wrong"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, 401)


class RbacTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        from accounts.models import UserProfile
        from cases.models import Case
        self.admin = User.objects.create_superuser("rbac-admin", "admin@example.com", "test-password")
        self.investigator = User.objects.create_user("rbac-investigator", password="test-password")
        self.viewer = User.objects.create_user("rbac-viewer", password="test-password")
        self.investigator_profile = UserProfile.objects.get(user=self.investigator)
        self.investigator_profile.role = UserProfile.ROLE_INVESTIGATOR
        self.investigator_profile.save(update_fields=["role"])
        self.viewer_profile = UserProfile.objects.get(user=self.viewer)
        self.viewer_profile.role = UserProfile.ROLE_VIEWER
        self.viewer_profile.save(update_fields=["role"])
        self.investigator.refresh_from_db()
        self.viewer.refresh_from_db()
        self.case = Case.objects.create(case_number="RBAC-1", title="RBAC", investigator_name="Historical")

    def test_unassigned_users_cannot_access_case(self):
        from rest_framework.test import APIClient
        for user in (self.investigator, self.viewer):
            client = APIClient()
            client.force_authenticate(user)
            self.assertEqual(client.get(f"/api/cases/{self.case.id}/").status_code, 404)

    def test_investigator_and_viewer_assignment_scope(self):
        from rest_framework.test import APIClient
        self.case.investigator_users.add(self.investigator)
        investigator_client = APIClient()
        investigator_client.force_authenticate(self.investigator)
        self.assertEqual(investigator_client.get(f"/api/cases/{self.case.id}/").status_code, 200)

        self.case.viewer_users.add(self.viewer)
        viewer_client = APIClient()
        viewer_client.force_authenticate(self.viewer)
        self.assertEqual(viewer_client.get(f"/api/cases/{self.case.id}/").status_code, 200)

    def test_removing_assignment_removes_access(self):
        from rest_framework.test import APIClient
        self.case.investigator_users.add(self.investigator)
        client = APIClient()
        client.force_authenticate(self.investigator)
        self.assertEqual(client.get(f"/api/cases/{self.case.id}/").status_code, 200)
        self.case.investigator_users.remove(self.investigator)
        self.assertEqual(client.get(f"/api/cases/{self.case.id}/").status_code, 404)

    def test_admin_access_is_independent_of_assignment(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(self.admin)
        self.assertEqual(client.get(f"/api/cases/{self.case.id}/").status_code, 200)

    def test_conflicting_assignment_is_rejected(self):
        from django.core.exceptions import ValidationError
        self.case.investigator_users.add(self.investigator)
        with self.assertRaises(ValidationError):
            self.case.viewer_users.add(self.investigator)

    def test_viewer_cannot_modify_evidence_timeline_users_or_reports(self):
        from evidence.models import Evidence
        from timeline.models import TimelineEvent

        self.case.viewer_users.add(self.viewer)
        evidence = Evidence.objects.create(
            case=self.case,
            title="RBAC evidence",
            evidence_type="document",
            file_hash="a" * 64,
        )
        timeline = TimelineEvent.objects.create(
            case=self.case,
            title="RBAC timeline",
            event_timestamp="2026-01-01T12:00:00Z",
            category="other",
        )
        client = APIClient()
        client.force_authenticate(self.viewer)

        upload = SimpleUploadedFile("viewer-upload.txt", b"viewer", content_type="text/plain")
        self.assertEqual(
            client.post(
                "/api/evidence/",
                {"case": self.case.id, "title": "Upload", "evidence_type": "document", "file": upload},
                format="multipart",
            ).status_code,
            403,
        )
        self.assertEqual(
            client.patch(f"/api/evidence/{evidence.id}/", {"title": "Changed"}, format="json").status_code,
            403,
        )
        self.assertEqual(client.delete(f"/api/evidence/{evidence.id}/").status_code, 403)
        self.assertEqual(client.get(f"/api/evidence/{evidence.id}/download/").status_code, 403)
        self.assertEqual(client.get(f"/api/evidence/{evidence.id}/verify/").status_code, 403)
        self.assertEqual(client.post(f"/api/evidence/{evidence.id}/backfill_hash/").status_code, 403)

        self.assertEqual(
            client.post(
                "/api/timeline/",
                {
                    "case": self.case.id,
                    "title": "Created",
                    "event_timestamp": "2026-01-02T12:00:00Z",
                    "category": "other",
                },
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(
            client.patch(f"/api/timeline/{timeline.id}/", {"title": "Changed"}, format="json").status_code,
            403,
        )
        self.assertEqual(client.delete(f"/api/timeline/{timeline.id}/").status_code, 403)

        self.assertEqual(
            client.post(
                "/api/reports/generate/",
                {"case": self.case.id, "report_title": "Viewer report"},
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(client.get("/api/users/").status_code, 403)
        self.assertEqual(
            client.post("/api/users/", {"username": "new", "password": "password", "role": "viewer"}).status_code,
            403,
        )

    def test_viewer_cannot_access_unassigned_case_records(self):
        from evidence.models import Evidence
        from timeline.models import TimelineEvent
        from cases.models import Case

        self.case.viewer_users.add(self.viewer)
        other_case = Case.objects.create(
            case_number="RBAC-SECRET",
            title="Secret",
            investigator_name="Other",
        )
        evidence = Evidence.objects.create(
            case=other_case,
            title="Secret evidence",
            evidence_type="document",
        )
        timeline = TimelineEvent.objects.create(
            case=other_case,
            title="Secret timeline",
            event_timestamp="2026-01-01T12:00:00Z",
            category="other",
        )
        client = APIClient()
        client.force_authenticate(self.viewer)

        self.assertIn(client.get(f"/api/cases/{other_case.id}/").status_code, (403, 404))
        self.assertIn(client.get(f"/api/evidence/{evidence.id}/").status_code, (403, 404))
        self.assertIn(client.get(f"/api/timeline/{timeline.id}/").status_code, (403, 404))

    def test_investigator_preserved_actions_on_assigned_case(self):
        from evidence.models import Evidence
        from timeline.models import TimelineEvent

        self.case.investigator_users.add(self.investigator)
        evidence = Evidence.objects.create(
            case=self.case,
            title="Assigned evidence",
            evidence_type="document",
        )
        from accounts.rbac import get_role, is_investigator
        self.assertEqual(get_role(self.investigator), "investigator")
        self.assertTrue(is_investigator(self.investigator))
        client = APIClient()
        client.force_authenticate(self.investigator)

        timeline_response = client.post(
            "/api/timeline/",
            {
                "case": self.case.id,
                "evidence": evidence.id,
                "title": "Investigator event",
                "event_timestamp": "2026-01-02T12:00:00Z",
                "category": "other",
            },
            format="json",
        )
        self.assertEqual(timeline_response.status_code, 201, timeline_response.data)
        event = TimelineEvent.objects.get(pk=timeline_response.data["id"])
        self.assertEqual(
            client.patch(
                f"/api/timeline/{event.id}/",
                {"title": "Updated investigator event"},
                format="json",
            ).status_code,
            200,
        )

        evidence_response = client.patch(
            f"/api/evidence/{evidence.id}/",
            {"title": "Updated assigned evidence"},
            format="json",
        )
        self.assertEqual(evidence_response.status_code, 200)

        report_response = client.post(
            "/api/reports/generate/",
            {"case": self.case.id, "report_title": "Investigator report"},
            format="json",
        )
        self.assertEqual(report_response.status_code, 200)

    def test_admin_preserved_user_management_and_cross_case_access(self):
        from cases.models import Case
        from accounts.rbac import get_role
        self.assertEqual(get_role(self.admin), "admin")
        other_case = Case.objects.create(
            case_number="RBAC-ADMIN-SECRET",
            title="Admin secret",
            investigator_name="Other",
        )
        client = APIClient()
        client.force_authenticate(self.admin)

        self.assertEqual(client.get("/api/users/").status_code, 200)
        self.assertEqual(client.get(f"/api/cases/{other_case.id}/").status_code, 200)
