from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum

from students.models import Student
from accountant.models import Payment, GradeFeeStructure
from academics.models import Mark, AttendanceRecord, Term


# -------------------------------------------------------------------
# STUDENT DASHBOARD  (unchanged)
# -------------------------------------------------------------------
# ======================================
# Student Dashboard View (Complete)
# ======================================
# ======================================
# Student Dashboard View (Final Fixed Version)
# ======================================
# ======================================
# Student Dashboard View (Final — Model-Accurate)
# ======================================
@login_required
def student_dashboard(request):
    from django.db.models import Sum
    from django.contrib import messages
    from accountant.models import Payment, GradeFeeStructure
    from academics.models import (
        Term,
        AttendanceRecord,
        Mark,
        Subject,
        TeachingAssignment,
        Classroom
    )
    from teachers.models import Teacher  # adjust path if different
    from students.models import Student

    try:
        # ---------------------------------
        # Get Student Profile
        # ---------------------------------
        student_profile = Student.objects.select_related("user", "classroom").get(user=request.user)

        # ---------------------------------
        # Active Term
        # ---------------------------------
        active_term = Term.objects.filter(is_active=True).first()

        # ---------------------------------
        # Fee Structure & Payment Data
        # ---------------------------------
        fee_structures = (
            GradeFeeStructure.objects
            .filter(classroom=student_profile.classroom)
            .select_related("fee_type")
        )

        payment_qs = Payment.objects.filter(student=student_profile)
        if active_term:
            payment_qs = payment_qs.filter(term=active_term)

        comp_required = comp_paid = opt_required = opt_paid = 0

        for f in fee_structures:
            due = f.amount or 0
            paid = (
                payment_qs.filter(fee_type=f.fee_type)
                .aggregate(total=Sum("amount"))["total"] or 0
            )

            if f.fee_type.is_compulsory:
                comp_required += due
                comp_paid += paid
            else:
                opt_required += due
                opt_paid += paid

        total_required = comp_required + opt_required
        total_paid = comp_paid + opt_paid
        total_balance = total_required - total_paid

        comp_percent = round(min((comp_paid / comp_required * 100) if comp_required else 0, 100), 1)
        opt_percent = round(min((opt_paid / opt_required * 100) if opt_required else 0, 100), 1)
        total_percent = round(min((total_paid / total_required * 100) if total_required else 0, 100), 1)

        # ---------------------------------
        # Academic Data: Attendance & Marks
        # ---------------------------------
        attendance_qs = AttendanceRecord.objects.filter(student=student_profile)
        marks_qs = Mark.objects.filter(student=student_profile)

        total_attendance = attendance_qs.count()
        subjects_with_marks = marks_qs.values("assignment__subject__name").distinct().count()

        # ---------------------------------
        # Subject & Teacher Information (Model-Accurate)
        # ---------------------------------
        subjects = (
            Subject.objects
            .filter(teachingassignment__classroom=student_profile.classroom)
            .values(
                "code",
                "name",
                "teachingassignment__teacher__first_name",
                "teachingassignment__teacher__last_name"
            )
            .distinct()
        )

        classteacher = getattr(student_profile.classroom, "classteacher", None)

        # ---------------------------------
        # Context for Template
        # ---------------------------------
        context = {
            "student": student_profile,
            "active_term": active_term.name if active_term else "—",

            # Fee details
            "comp_required": comp_required,
            "comp_paid": comp_paid,
            "comp_balance": comp_required - comp_paid,
            "comp_percent": comp_percent,
            "opt_required": opt_required,
            "opt_paid": opt_paid,
            "opt_balance": opt_required - opt_paid,
            "opt_percent": opt_percent,
            "total_required": total_required,
            "total_paid": total_paid,
            "total_balance": total_balance,
            "total_percent": total_percent,

            # Academic details
            "attendance": list(attendance_qs.values("date", "status")),
            "marks": list(marks_qs.values("assignment__subject__name", "score", "term__name")),
            "attendance_count": total_attendance,
            "subjects_with_marks": subjects_with_marks,

            # Subject-teacher info
            "subjects": list(subjects),
            "classteacher": classteacher,
        }

        return render(request, "students/student_dashboard.html", context)

    except Student.DoesNotExist:
        messages.error(request, "No student profile linked to your account.")
        return redirect("login")


# -------------------------------------------------------------------
# STUDENT FEES PAGE  (fixed: per-fee-type rows + consistent totals)
# -------------------------------------------------------------------
@login_required
def student_fees(request):
    try:
        student = Student.objects.get(user=request.user)

        # Prefer active term if present
        active_term = Term.objects.filter(is_active=True).first()

        # Fee structure for the student's current classroom (authoritative totals)
        structures = (
            GradeFeeStructure.objects
            .filter(classroom=student.classroom)
            .select_related("fee_type")
            .order_by("fee_type__priority", "fee_type__name")
        )
        # Fee structure for the student's current classroom (authoritative totals)


        # Payments queryset (scope to active term if it exists)
        payments_qs = Payment.objects.filter(student=student)
        if active_term:
            payments_qs = payments_qs.filter(term=active_term)

        # Build per-fee rows: total_due, paid (from Payment), balance
        fee_rows = []
        total_required = Decimal("0.00")
        total_paid = Decimal("0.00")

        for s in structures:
            fee_type = s.fee_type
            due = Decimal(s.amount or 0)

            paid = (
                payments_qs.filter(fee_type=fee_type)
                .aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
            )
            paid = Decimal(paid)

            balance = due - paid

            fee_rows.append({
                "name": fee_type.name,
                "total_due": due,
                "amount_paid": paid,
                "balance": balance,
                "is_compulsory": getattr(fee_type, "is_compulsory", True),
            })

            total_required += due
            total_paid += paid

        balance = total_required - total_paid
        percent_paid = 0.0
        if total_required > 0:
            percent_paid = float((total_paid / total_required) * 100)
        # Cap at 100 for display (overpayment will be shown separately)
        percent_paid = round(min(percent_paid, 100.0), 1)

        # Minimal list for chart: (date, amount)
        payments = list(
            payments_qs.values("amount", "date", "fee_type__name").order_by("date")
        )

        context = {
            "student": student,
            "active_term": active_term.name if active_term else "—",
            "fee_rows": fee_rows,
            "total_required": total_required,
            "total_paid": total_paid,
            "balance": balance,
            "percent_paid": percent_paid,
            "payments": payments,
        }

        return render(request, "students/fees.html", context)

    except Student.DoesNotExist:
        messages.error(request, "No student profile linked to your account.")
        return redirect("student_dashboard")


# -------------------------------------------------------------------
# STUDENT PERFORMANCE PAGE (already OK)
# -------------------------------------------------------------------
@login_required
def student_performance(request):
    try:
        student = Student.objects.get(user=request.user)
        marks = (
            Mark.objects.filter(student=student)
            .select_related("assignment__subject", "term")
            .values("assignment__subject__name", "score", "term__name")
        )

        context = {"student": student, "marks": list(marks)}
        return render(request, "students/performance.html", context)

    except Exception:
        messages.error(request, "Performance records not found for this student.")
        return redirect("student_dashboard")


# -------------------------------------------------------------------
# PLACEHOLDERS FOR DOWNLOAD BUTTONS
# -------------------------------------------------------------------
@login_required
def download_report_card(request):
    messages.info(request, "Report card download feature coming soon.")
    return redirect("student_performance")


@login_required
def download_fee_structure(request):
    messages.info(request, "Fee structure download feature coming soon.")
    return redirect("student_fees")
