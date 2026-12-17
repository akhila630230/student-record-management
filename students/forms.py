from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Student


class BootstrapAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class AttendanceDateForm(forms.Form):
    attendance_date = forms.DateField(
        widget=forms.DateInput(
            attrs={
                "class": "form-control",
                "type": "date",
                "id": "attendance-date",
            },
        )
    )


class AttendanceMonthForm(forms.Form):
    month = forms.DateField(
        input_formats=["%Y-%m"],
        widget=forms.DateInput(
            format="%Y-%m",
            attrs={
                "class": "form-control",
                "type": "month",
                "id": "report-month",
            },
        ),
    )


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = (
            "student_name",
            "roll_number",
            "age",
            "gender",
            "department",
            "email",
            "phone",
            "marks",
        )
        labels = {
            "student_name": "Student Name",
            "roll_number": "Roll Number",
            "phone": "Phone Number",
            "marks": "Marks",
        }
        widgets = {
            "student_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter student name"}
            ),
            "roll_number": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter roll number"}
            ),
            "age": forms.NumberInput(
                attrs={"class": "form-control", "placeholder": "Enter age", "min": 0}
            ),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "department": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter department"}
            ),
            "email": forms.EmailInput(
                attrs={"class": "form-control", "placeholder": "Enter email address"}
            ),
            "phone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter phone number"}
            ),
            "marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter marks",
                    "min": 0,
                    "max": 100,
                    "step": "0.01",
                }
            ),
        }
