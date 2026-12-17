from decimal import Decimal
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Student


class StudentModelTests(TestCase):
    def test_string_representation(self):
        student = Student(
            roll_number="STU-001",
            student_name="Asha Rao",
            age=20,
            gender="Female",
            department="Science",
            email="asha@example.com",
            phone="5551234567",
            marks="87.50",
        )

        self.assertEqual(str(student), "STU-001 - Asha Rao")


class AuthenticationViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="student-manager",
            password="test-password-7391",
        )

    def test_student_dashboard_redirects_anonymous_user_to_login(self):
        response = self.client.get(reverse("student_list"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('student_list')}",
        )

    def test_attendance_pages_require_login(self):
        response = self.client.get(reverse("daily_attendance"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('daily_attendance')}",
        )

    def test_login_authenticates_user_and_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("login"),
            {"username": "student-manager", "password": "test-password-7391"},
        )

        self.assertRedirects(response, reverse("student_list"))

    def test_logout_ends_session_and_redirects_to_login(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("login"))
        protected_response = self.client.get(reverse("student_list"))
        self.assertRedirects(
            protected_response,
            f"{reverse('login')}?next={reverse('student_list')}",
        )


class AuthenticatedTestCase(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="student-manager",
            password="test-password-7391",
        )
        self.client.force_login(self.user)


class AddStudentViewTests(AuthenticatedTestCase):
    def student_data(self, **overrides):
        data = {
            "student_name": "Asha Rao",
            "roll_number": "STU-001",
            "age": "20",
            "gender": "Female",
            "department": "Science",
            "email": "asha@example.com",
            "phone": "5551234567",
            "marks": "87.50",
        }
        data.update(overrides)
        return data

    def test_add_page_displays_form(self):
        response = self.client.get(reverse("add_student"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "student_add.html")
        self.assertContains(response, "Create Student")

    def test_valid_submission_creates_student_and_redirects(self):
        response = self.client.post(
            reverse("add_student"),
            self.student_data(),
        )

        self.assertRedirects(response, reverse("student_list"))
        student = Student.objects.get(roll_number="STU-001")
        self.assertTrue(student.is_active)
        self.assertIsNotNone(student.created_at)

    def test_marks_above_100_are_rejected(self):
        response = self.client.post(
            reverse("add_student"),
            self.student_data(marks="100.01"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ensure this value is less than or equal to 100.")
        self.assertEqual(Student.objects.count(), 0)


class StudentDashboardTests(AuthenticatedTestCase):
    def create_student(
        self, roll_number, student_name, department, gender="Other", is_active=True
    ):
        return Student.objects.create(
            roll_number=roll_number,
            student_name=student_name,
            age=20,
            gender=gender,
            department=department,
            email=f"{roll_number.lower()}@example.com",
            phone="5551234567",
            marks="75.00",
            is_active=is_active,
        )

    def test_dashboard_shows_counts_and_newest_registrations(self):
        older_student = self.create_student(
            "STU-001", "Alex One", "Science", gender="Male"
        )
        middle_student = self.create_student(
            "STU-002", "Blair Two", "Arts", gender="Female", is_active=False
        )
        newest_student = self.create_student("STU-003", "Casey Three", "Science")
        now = timezone.now()
        Student.objects.filter(pk=older_student.pk).update(
            created_at=now - timedelta(days=2)
        )
        Student.objects.filter(pk=middle_student.pk).update(
            created_at=now - timedelta(days=1)
        )

        response = self.client.get(reverse("student_list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_students"], 3)
        self.assertEqual(response.context["active_students"], 2)
        self.assertEqual(response.context["male_students"], 1)
        self.assertEqual(response.context["female_students"], 1)
        self.assertEqual(response.context["department_count"], 2)
        self.assertEqual(
            list(response.context["recent_students"]),
            [newest_student, middle_student, older_student],
        )
        self.assertContains(response, "Recent Student Registrations")


class StudentSearchTests(AuthenticatedTestCase):
    def setUp(self):
        super().setUp()
        self.student = Student.objects.create(
            roll_number="BIO-204",
            student_name="Maya Patel",
            age=19,
            gender="Female",
            department="Biology",
            email="maya@example.com",
            phone="5551234567",
            marks="91.00",
        )
        Student.objects.create(
            roll_number="CHEM-105",
            student_name="Noah Chen",
            age=20,
            gender="Male",
            department="Chemistry",
            email="noah@example.com",
            phone="5559876543",
            marks="82.00",
        )

    def test_search_matches_name_case_insensitively(self):
        response = self.client.get(reverse("student_list"), {"q": "mAyA"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["students"]), [self.student])

    def test_search_matches_roll_number(self):
        response = self.client.get(reverse("student_list"), {"q": "BIO-204"})

        self.assertEqual(list(response.context["students"]), [self.student])


class EditStudentViewTests(AuthenticatedTestCase):
    def setUp(self):
        super().setUp()
        self.student = Student.objects.create(
            roll_number="STU-010",
            student_name="Jordan Lee",
            age=21,
            gender="Other",
            department="History",
            email="jordan@example.com",
            phone="5551000000",
            marks="70.00",
        )

    def test_edit_page_displays_existing_student(self):
        response = self.client.get(
            reverse("edit_student", args=[self.student.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "student_form.html")
        self.assertContains(response, "Edit Student")
        self.assertContains(response, "Jordan Lee")

    def test_valid_edit_updates_student(self):
        response = self.client.post(
            reverse("edit_student", args=[self.student.pk]),
            {
                "student_name": "Jordan Park",
                "roll_number": "STU-010",
                "age": "22",
                "gender": "Other",
                "department": "History",
                "email": "jordan.park@example.com",
                "phone": "5551000001",
                "marks": "88.50",
            },
        )

        self.assertRedirects(response, reverse("student_list"))
        self.student.refresh_from_db()
        self.assertEqual(self.student.student_name, "Jordan Park")
        self.assertEqual(self.student.marks, Decimal("88.50"))


class DeleteStudentViewTests(AuthenticatedTestCase):
    def setUp(self):
        super().setUp()
        self.student = Student.objects.create(
            roll_number="STU-020",
            student_name="Taylor Kim",
            age=18,
            gender="Female",
            department="Math",
            email="taylor@example.com",
            phone="5552000000",
            marks="95.00",
        )

    def test_get_displays_confirmation_without_deleting(self):
        response = self.client.get(
            reverse("delete_student", args=[self.student.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "student_confirm_delete.html")
        self.assertTrue(Student.objects.filter(pk=self.student.pk).exists())

    def test_post_deletes_student(self):
        response = self.client.post(
            reverse("delete_student", args=[self.student.pk])
        )

        self.assertRedirects(response, reverse("student_list"))
        self.assertFalse(Student.objects.filter(pk=self.student.pk).exists())


class AttendanceViewTests(AuthenticatedTestCase):
    def setUp(self):
        super().setUp()
        self.student_one = self.create_student("ATT-001", "Sam One")
        self.student_two = self.create_student("ATT-002", "Sam Two")

    def create_student(self, roll_number, student_name):
        return Student.objects.create(
            roll_number=roll_number,
            student_name=student_name,
            age=20,
            gender="Other",
            department="Science",
            email=f"{roll_number.lower()}@example.com",
            phone="5551234567",
            marks="80.00",
        )

    def mark_attendance(self, attendance_date, present_students):
        data = {"attendance_date": attendance_date}
        if present_students:
            data["present_ids"] = [str(student.pk) for student in present_students]
        return self.client.post(reverse("daily_attendance"), data)

    def test_daily_attendance_marks_present_and_absent_students(self):
        response = self.mark_attendance("2026-12-17", [self.student_one])

        self.assertRedirects(
            response,
            f"{reverse('daily_attendance')}?date=2026-12-17",
        )
        self.student_one.refresh_from_db()
        self.student_two.refresh_from_db()
        self.assertIs(self.student_one.attendance_records["2026-12-17"], True)
        self.assertIs(self.student_two.attendance_records["2026-12-17"], False)

    def test_submitting_same_date_updates_existing_attendance(self):
        self.mark_attendance("2026-12-17", [self.student_one])
        self.mark_attendance("2026-12-17", [self.student_two])

        self.student_one.refresh_from_db()
        self.student_two.refresh_from_db()
        self.assertIs(self.student_one.attendance_records["2026-12-17"], False)
        self.assertIs(self.student_two.attendance_records["2026-12-17"], True)

    def test_daily_status_filter_shows_only_matching_students(self):
        self.mark_attendance("2026-12-17", [self.student_one])

        response = self.client.get(
            reverse("daily_attendance"),
            {"date": "2026-12-17", "status": "present"},
        )

        self.assertEqual(
            [row["student"] for row in response.context["attendance_rows"]],
            [self.student_one],
        )
        self.assertEqual(response.context["absent_count"], 1)

    def test_monthly_report_calculates_percentage_and_flags_below_75(self):
        self.mark_attendance("2026-12-01", [self.student_one, self.student_two])
        self.mark_attendance("2026-12-02", [self.student_one, self.student_two])
        self.mark_attendance("2026-12-03", [self.student_two])

        response = self.client.get(
            reverse("monthly_attendance_report"),
            {"month": "2026-12"},
        )

        self.assertEqual(response.status_code, 200)
        report_by_student = {
            row["student"].pk: row for row in response.context["report_rows"]
        }
        self.assertEqual(report_by_student[self.student_one.pk]["percentage"], 66.7)
        self.assertTrue(report_by_student[self.student_one.pk]["below_threshold"])
        self.assertEqual(report_by_student[self.student_two.pk]["percentage"], 100.0)
        self.assertEqual(
            [row["student"] for row in response.context["below_threshold_rows"]],
            [self.student_one],
        )

    def test_monthly_report_defaults_to_current_month(self):
        response = self.client.get(reverse("monthly_attendance_report"))
        today = timezone.localdate()

        self.assertEqual(
            response.context["selected_month"],
            today.replace(day=1),
        )
