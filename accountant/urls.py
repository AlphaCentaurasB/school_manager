# ============================================================
# accountant/urls.py
# ============================================================

from django.urls import path
from . import views

urlpatterns = [
    # Dashboard & analytics
    path("", views.accountant_dashboard, name="accountant_dashboard"),
    path("ajax/dashboard-data/", views.get_dashboard_data, name="get_dashboard_data"),
    path("get_dashboard_data/", views.get_dashboard_data, name="get_dashboard_data"),

    # Payments management
    path("record-payment-auto/", views.record_payment_auto, name="record_payment_auto"),
    path("record-payment/", views.record_payment, name="record_payment"),
    path("modify-payment/", views.modify_payment, name="modify_payment"),
    path("payment-history/<int:student_id>/", views.payment_history, name="payment_history"),
    path("payment/edit/<int:payment_id>/", views.edit_payment, name="edit_payment"),
    path("payment/delete/<int:payment_id>/", views.delete_payment, name="delete_payment"),
    path("get-student-balance/", views.get_student_balance, name="get_student_balance"),
    


    # Fee details & grade summaries (kept for backward compatibility)
    path("student/<int:student_id>/", views.student_fee_detail, name="student_fee_detail"),
    path("grade/<int:grade_id>/", views.grade_fee_summary, name="grade_fee_summary"),

    # Advanced filters & analytics
    path("filter-by-percentage/", views.filter_by_percentage, name="filter_by_percentage"),
]
