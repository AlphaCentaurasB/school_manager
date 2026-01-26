# ================================
# timetable/urls.py (FULL)
# ================================
from django.urls import path
from . import views

urlpatterns = [
    # Admin Home (manage classes + terms)
    path("admin/", views.timetable_admin_home, name="timetable_admin_home"),

    # Classroom configuration (duration, schedules, weekly requirements)
    path(
        "admin/class/<int:classroom_id>/",
        views.configure_classroom,
        name="configure_classroom",
    ),

    # Generate timetable for a given classroom + term
    path(
        "admin/class/<int:classroom_id>/generate/",
        views.generate_classroom_timetable,
        name="generate_classroom_timetable",
    ),

    # View timetable for a classroom
    path(
        "class/<int:classroom_id>/",
        views.view_class_timetable,
        name="view_class_timetable",
    ),

    # Teacher's personal timetable
    path(
        "me/teacher/",
        views.my_teacher_timetable,
        name="my_teacher_timetable",
    ),

    # Student's personal timetable
    path(
        "me/student/",
        views.my_student_timetable,
        name="my_student_timetable",
    ),
]