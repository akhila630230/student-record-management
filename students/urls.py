from django.urls import path

from . import views


urlpatterns = [
    path("", views.student_list, name="student_list"),
    path("add/", views.add_student, name="add_student"),
    path("edit/<int:student_id>/", views.edit_student, name="edit_student"),
    path("delete/<int:student_id>/", views.delete_student, name="delete_student"),
    path("attendance/", views.daily_attendance, name="daily_attendance"),
    path(
        "attendance/monthly/",
        views.monthly_attendance_report,
        name="monthly_attendance_report",
    ),
]
