from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required


# ----------------------
# Authentication
# ----------------------

def login_view(request):
    """
    Handles user login and redirects based on their role.
    """
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # Redirect based on role
            if user.role == "student":
                return redirect("student_dashboard")
            elif user.role == "teacher":
                return redirect("teacher_dashboard")
            elif user.role == "accountant":
                return redirect("accountant_dashboard")
            elif user.role in ["principal", "ceo"]:
                return redirect("admin_dashboard")
            else:
                messages.error(request, "Unknown role.")
        else:
            messages.error(request, "Invalid username or password")

    return render(request, "portal/login.html")


def logout_view(request):
    """
    Logs out the current user and redirects to the login page.
    """
    logout(request)
    return redirect("login")


# ----------------------
# Global Dashboards
# ----------------------

@login_required
def accountant_dashboard(request):
    """
    Placeholder accountant dashboard.
    (Real logic now handled in accountant/views.py)
    """
    return render(request, "portal/accountant_dashboard.html")


@login_required
def admin_dashboard(request):
    """
    Dashboard for Principal/CEO users.
    Displays an overview of system-wide information.
    """
    return render(request, "portal/admin_dashboard.html")
