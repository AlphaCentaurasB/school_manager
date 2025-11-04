# ============================================================
# portal/urls.py  |  Redirects root (/portal/) → login page
# ============================================================

from django.urls import path
from django.shortcuts import redirect
from . import views

urlpatterns = [
    # Root of the portal: redirect to login page
    path("", lambda request: redirect("login", permanent=False)),

    # ---------------------------
    # Authentication Routes
    # ---------------------------
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # ---------------------------
    # Dashboards (by Role)
    # ---------------------------
    path("admin/", views.admin_dashboard, name="admin_dashboard"),
    path("accountant/", views.accountant_dashboard, name="accountant_dashboard"),
]
