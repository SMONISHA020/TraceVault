from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Case


class CaseApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            username="analyst",
            password="TraceVault-Test-Password!",
            email="analyst@example.com",
        )

    def test_cases_require_authentication(self):
        response = self.client.get("/api/cases/")
        self.assertEqual(response.status_code, 403)

    def test_authenticated_user_can_create_and_delete_case(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            "/api/cases/",
            {
                "case_number": "TV-001",
                "title": "Test case",
                "description": "Test",
                "investigator_name": "Analyst",
                "status": "open",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        case = Case.objects.get(case_number="TV-001")
        response = self.client.delete(f"/api/cases/{case.id}/")
        self.assertEqual(response.status_code, 204)

    def test_case_filters_can_be_combined(self):
        self.client.force_authenticate(user=self.user)
        Case.objects.create(
            case_number="TV-SEARCH-1",
            title="Network intrusion",
            investigator_name="Alice",
            status="open",
        )
        Case.objects.create(
            case_number="TV-SEARCH-2",
            title="Payment review",
            investigator_name="Bob",
            status="in_progress",
        )

        response = self.client.get(
            "/api/cases/",
            {"search": "network", "status": "open", "investigator": "Alice"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["case_number"] for item in response.data], ["TV-SEARCH-1"])

        response = self.client.get("/api/cases/", {"status": "pending"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["status"], "in_progress")

    def test_searches_case_number_title_and_investigator(self):
        self.client.force_authenticate(user=self.user)
        Case.objects.create(
            case_number="TV-NUM-42",
            title="Unique Payment Review",
            investigator_name="Morgan Analyst",
            status="open",
        )
        for search in ("TV-NUM-42", "Payment Review", "Morgan Analyst"):
            with self.subTest(search=search):
                response = self.client.get("/api/cases/", {"search": search})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.data), 1)
                self.assertEqual(response.data[0]["case_number"], "TV-NUM-42")

    def test_status_filters_match_model_values(self):
        self.client.force_authenticate(user=self.user)
        for case_status in ("open", "in_progress", "closed"):
            Case.objects.create(
                case_number=f"TV-{case_status}",
                title=f"{case_status} case",
                investigator_name="Status Analyst",
                status=case_status,
            )

        for filter_status, model_status in (
            ("open", "open"),
            ("pending", "in_progress"),
            ("closed", "closed"),
        ):
            with self.subTest(filter_status=filter_status):
                response = self.client.get("/api/cases/", {"status": filter_status})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.data)
                self.assertTrue(all(item["status"] == model_status for item in response.data))

    def test_case_date_range_and_invalid_range(self):
        self.client.force_authenticate(user=self.user)
        Case.objects.create(
            case_number="TV-DATE-1",
            title="Dated case",
            investigator_name="Alice",
            status="closed",
        )
        today = timezone.now().date()
        response = self.client.get(
            "/api/cases/",
            {"start_date": str(today), "end_date": str(today)},
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            "/api/cases/",
            {"start_date": str(today), "end_date": str(today - timedelta(days=1))},
        )
        self.assertEqual(response.status_code, 400)

    def test_investigator_list_is_authenticated(self):
        self.client.force_authenticate(user=self.user)
        Case.objects.create(
            case_number="TV-INV-1",
            title="Investigator case",
            investigator_name="Alice",
            status="open",
        )
        response = self.client.get("/api/cases/investigators/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Alice", response.data)
