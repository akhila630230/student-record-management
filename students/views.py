from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import AttendanceDateForm, AttendanceMonthForm, StudentForm
from .models import Student


@login_required
def student_list(request):
    search_query = request.GET.get("q", "").strip()
    students = Student.objects.order_by("roll_number")
    if search_query:
        students = students.filter(
            Q(student_name__icontains=search_query)
            | Q(roll_number__icontains=search_query)
        )

    recent_students = Student.objects.order_by("-created_at", "-pk")[:5]
    return render(
        request,
        "student_list.html",
        {
            "students": students,
            "search_query": search_query,
            "total_students": Student.objects.count(),
            "active_students": Student.objects.filter(is_active=True).count(),
            "male_students": Student.objects.filter(gender="Male").count(),
            "female_students": Student.objects.filter(gender="Female").count(),
            "department_count": (
                Student.objects.values("department").distinct().count()
            ),
            "recent_students": recent_students,
        },
    )


@login_required
def add_student(request):
    if request.method == "POST":
        form = StudentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Student added successfully.")
            return redirect("student_list")
    else:
        form = StudentForm()

    return render(
        request,
        "student_add.html",
        {
            "form": form,
            "page_title": "Add Student",
            "submit_label": "Create Student",
        },
    )


@login_required
def edit_student(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    if request.method == "POST":
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, "Student updated successfully.")
            return redirect("student_list")
    else:
        form = StudentForm(instance=student)

    return render(
        request,
        "student_form.html",
        {
            "form": form,
            "page_title": "Edit Student",
            "submit_label": "Save Changes",
            "student": student,
        },
    )


@login_required
def delete_student(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    if request.method == "POST":
        student.delete()
        messages.success(request, "Student deleted successfully.")
        return redirect("student_list")

    return render(
        request,
        "student_confirm_delete.html",
        {"student": student},
    )


@login_required
def daily_attendance(request):
    if request.method == "POST":
        date_form = AttendanceDateForm(request.POST)
    else:
        selected_date_value = request.GET.get(
            "date", timezone.localdate().isoformat()
        )
        date_form = AttendanceDateForm(
            {"attendance_date": selected_date_value}
        )

    date_is_valid = date_form.is_valid()
    selected_date = (
        date_form.cleaned_data["attendance_date"] if date_is_valid else None
    )

    if request.method == "POST" and date_is_valid:
        students = list(Student.objects.order_by("roll_number"))
        present_ids = set(request.POST.getlist("present_ids"))
        student_ids = {str(student.pk) for student in students}

        if not present_ids.issubset(student_ids):
            date_form.add_error(None, "The attendance submission contains an unknown student.")
        else:
            date_key = selected_date.isoformat()
            with transaction.atomic():
                for student in students:
                    attendance_records = dict(student.attendance_records or {})
                    attendance_records[date_key] = str(student.pk) in present_ids
                    student.attendance_records = attendance_records
                    student.save(update_fields=["attendance_records"])

            messages.success(
                request,
                f"Attendance saved for {selected_date:%B %d, %Y}.",
            )
            return redirect(
                f"{reverse('daily_attendance')}?date={selected_date.isoformat()}"
            )

    students = Student.objects.order_by("roll_number")
    date_key = selected_date.isoformat() if selected_date else None
    attendance_rows = []
    for student in students:
        records = student.attendance_records or {}
        is_marked = date_key in records if date_key else False
        attendance_rows.append(
            {
                "student": student,
                "is_marked": is_marked,
                "is_present": records.get(date_key) is True if date_key else False,
            }
        )

    present_count = sum(
        row["is_marked"] and row["is_present"] for row in attendance_rows
    )
    absent_count = sum(
        row["is_marked"] and not row["is_present"] for row in attendance_rows
    )
    status_filter = request.GET.get("status", "all")
    if status_filter not in {"all", "present", "absent", "unmarked"}:
        status_filter = "all"

    visible_rows = attendance_rows
    if status_filter == "present":
        visible_rows = [
            row for row in attendance_rows if row["is_marked"] and row["is_present"]
        ]
    elif status_filter == "absent":
        visible_rows = [
            row for row in attendance_rows if row["is_marked"] and not row["is_present"]
        ]
    elif status_filter == "unmarked":
        visible_rows = [row for row in attendance_rows if not row["is_marked"]]

    return render(
        request,
        "attendance_daily.html",
        {
            "date_form": date_form,
            "selected_date": selected_date,
            "selected_date_key": date_key,
            "attendance_rows": visible_rows,
            "status_filter": status_filter,
            "present_count": present_count,
            "absent_count": absent_count,
            "unmarked_count": len(attendance_rows) - present_count - absent_count,
        },
    )


@login_required
def monthly_attendance_report(request):
    if "month" in request.GET:
        month_form = AttendanceMonthForm(request.GET)
        selected_month = (
            month_form.cleaned_data["month"] if month_form.is_valid() else None
        )
    else:
        today = timezone.localdate()
        selected_month = date(today.year, today.month, 1)
        month_form = AttendanceMonthForm(
            initial={"month": selected_month}
        )

    report_rows = []

    if selected_month:
        month_prefix = selected_month.strftime("%Y-%m-")
        for student in Student.objects.order_by("student_name", "roll_number"):
            records = student.attendance_records or {}
            month_records = {
                attendance_date: is_present
                for attendance_date, is_present in records.items()
                if attendance_date.startswith(month_prefix)
            }
            days_marked = len(month_records)
            days_present = sum(month_records.values())
            percentage = (
                round(days_present * 100 / days_marked, 1)
                if days_marked
                else None
            )
            report_rows.append(
                {
                    "student": student,
                    "days_marked": days_marked,
                    "days_present": days_present,
                    "days_absent": days_marked - days_present,
                    "percentage": percentage,
                    "below_threshold": percentage is not None and percentage < 75,
                }
            )

        report_rows.sort(
            key=lambda row: (
                row["percentage"] is None,
                row["percentage"] if row["percentage"] is not None else 0,
                row["student"].student_name.lower(),
            )
        )

    return render(
        request,
        "attendance_monthly_report.html",
        {
            "month_form": month_form,
            "selected_month": selected_month,
            "report_rows": report_rows,
            "below_threshold_rows": [
                row for row in report_rows if row["below_threshold"]
            ],
        },
    )
