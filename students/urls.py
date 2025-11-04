from django.urls import path
from . import views

urlpatterns = [
    path("", views.student_dashboard, name="student_dashboard"),
    path("performance/", views.student_performance, name="student_performance"),
    path("fees/", views.student_fees, name="student_fees"),
    path("download_report_card/", views.download_report_card, name="download_report_card"),
    path("download_fee_structure/", views.download_fee_structure, name="download_fee_structure"),  # ✅ add this line
]
