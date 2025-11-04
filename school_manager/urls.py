from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    # Django Admin
    path("admin/", admin.site.urls),

    # Main portal (login/logout + dashboards)
    path("portal/", include("portal.urls")),

    # Students module
    path("students/", include("students.urls")),

    # Teachers module
    path("teachers/", include("teachers.urls")),

    # Accountant module
    path("accountant/", include("accountant.urls")),
]
