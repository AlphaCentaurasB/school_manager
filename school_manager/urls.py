from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect

urlpatterns = [
    # Root route → redirect to portal
    path("", include("landing.urls")),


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

    # Timetable
    path("timetable/", include("timetable.urls")),
    
    #Payments (MPESA integration logic)
    path("payments/", include("payments.urls")),


]

