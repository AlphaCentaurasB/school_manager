from django.urls import path
from . import views

urlpatterns = [
    path("", views.teacher_dashboard, name="teacher_dashboard"),
    path("marks/", views.record_mark, name="record_mark"),
    path("attendance/", views.record_attendance, name="record_attendance"),

    # ✅ New AJAX endpoints
    path("ajax/get-students/", views.get_students_by_classroom, name="get_students_by_classroom"),
    path("ajax/get-dashboard-data/", views.get_dashboard_data, name="get_dashboard_data"),
]
