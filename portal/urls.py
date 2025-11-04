from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # Dashboards (global roles)
    path("admin/", views.admin_dashboard, name="admin_dashboard"),
    path("accountant/", views.accountant_dashboard, name="accountant_dashboard"),
]
