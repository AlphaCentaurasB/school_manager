# ============================================================
# teachers/views.py (Fixed Decimal arithmetic)
# ============================================================

from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Avg, Count, Sum, F, Q, Max, Min
from django.http import JsonResponse

from students.models import Student
from academics.models import (
    Mark,
    AttendanceRecord,
    Subject,
    Term,
    TeachingAssignment,
    Classroom,
)
from accountant.models import Payment


# ============================================================
# Teacher Dashboard (Enhanced)
# ============================================================
@login_required(login_url="/portal/login/")
def teacher_dashboard(request):
    """Displays dashboard summaries for teachers."""
    if not hasattr(request.user, "role") or request.user.role != "teacher":
        messages.error(request, "You are not authorized to access this page.")
        return redirect("/portal/login/")

    teacher = request.user
    homeroom_class = Classroom.objects.filter(homeroom_teacher=teacher).first()
    is_homeroom_teacher = homeroom_class is not None
    assignments = TeachingAssignment.objects.filter(
        teacher=teacher
    ).select_related("subject", "classroom", "term")

    academic_data, attendance_data, fee_data = {}, {}, {}

    # ============================================================
    # 🏫 HOMEROOM TEACHER
    # ============================================================
    if is_homeroom_teacher:
        classroom = homeroom_class

        # --- Academic Aggregates ---
        marks = Mark.objects.filter(student__classroom=classroom)
        subject_stats = (
            marks.values("assignment__subject__name")
            .annotate(
                average_score=Avg("score"),
                highest_score=Max("score"),
                lowest_score=Min("score"),
                count=Count("id"),
            )
            .order_by("assignment__subject__name")
        )
        academic_data = list(subject_stats)

        # --- Attendance Aggregates ---
        attendance = AttendanceRecord.objects.filter(student__classroom=classroom)
        total_present = attendance.filter(status="present").count()
        total_absent = attendance.filter(status="absent").count()
        total_late = attendance.filter(status="late").count()
        total_records = attendance.count() or 1

        attendance_data = {
            "present": total_present,
            "absent": total_absent,
            "late": total_late,
            "present_pct": round((total_present / total_records) * 100, 1),
            "absent_pct": round((total_absent / total_records) * 100, 1),
            "late_pct": round((total_late / total_records) * 100, 1),
        }

        # --- Fee Aggregates ---
        students = Student.objects.filter(classroom=classroom)
        fee_percentages = []
        for s in students:
            total_paid = Payment.objects.filter(student=s).aggregate(Sum("amount"))[
                "amount__sum"
            ] or Decimal("0.00")
            fee_balance = s.fee_balance or Decimal("0.00")
            total_due = total_paid + fee_balance
            if total_due > 0:
                completion = (total_paid / total_due) * 100
                fee_percentages.append(completion)

        avg_completion = (
            round(sum(fee_percentages) / len(fee_percentages), 1)
            if fee_percentages
            else 0.0
        )
        fee_data = {"avg_completion": avg_completion, "student_count": students.count()}

    # ============================================================
    # 📚 REGULAR TEACHER
    # ============================================================
    else:
        academic_data = []
        for assignment in assignments:
            marks = Mark.objects.filter(assignment=assignment)
            if marks.exists():
                academic_data.append(
                    {
                        "classroom": assignment.classroom.name,
                        "subject": assignment.subject.name,
                        "avg_score": round(marks.aggregate(Avg("score"))["score__avg"], 1),
                        "max_score": marks.aggregate(Max("score"))["score__max"],
                        "min_score": marks.aggregate(Min("score"))["score__min"],
                        "count": marks.count(),
                    }
                )
        attendance_data = None
        fee_data = None

    context = {
        "teacher": teacher,
        "assignments": assignments,
        "is_homeroom_teacher": is_homeroom_teacher,
        "homeroom_class": homeroom_class,
        "academic_data": academic_data,
        "attendance_data": attendance_data,
        "fee_data": fee_data,
    }

    return render(request, "teachers/dashboard.html", context)


# ============================================================
# Record Mark
# ============================================================
@login_required(login_url="/portal/login/")
def record_mark(request):
    """Allows a teacher to record or update marks."""
    if not hasattr(request.user, "role") or request.user.role != "teacher":
        messages.error(request, "You are not authorized to perform this action.")
        return redirect("/portal/login/")

    if request.method == "POST":
        student_id = request.POST.get("student")
        subject_id = request.POST.get("subject")
        term_id = request.POST.get("term")
        score = request.POST.get("score")

        student = get_object_or_404(Student, id=student_id)
        subject = get_object_or_404(Subject, id=subject_id)
        term = get_object_or_404(Term, id=term_id)

        assignment = TeachingAssignment.objects.filter(
            teacher=request.user,
            subject=subject,
            classroom=student.classroom,
            term=term,
        ).first()

        if not assignment:
            messages.error(
                request,
                f"You are not assigned to teach {subject.name} "
                f"in {student.classroom} for {term}.",
            )
            return redirect("record_mark")

        Mark.objects.update_or_create(
            student=student,
            assignment=assignment,
            term=term,
            defaults={"score": score, "recorded_by": request.user},
        )

        messages.success(request, "Mark recorded successfully!")
        return redirect("teacher_dashboard")

    teacher_assignments = TeachingAssignment.objects.filter(teacher=request.user)
    subjects = Subject.objects.filter(
        id__in=teacher_assignments.values_list("subject_id", flat=True)
    ).distinct()
    students = Student.objects.filter(
        classroom__in=teacher_assignments.values_list("classroom_id", flat=True)
    ).distinct()
    terms = Term.objects.all()

    context = {
        "students": students,
        "subjects": subjects,
        "terms": terms,
        "teacher": {"assignments": teacher_assignments},
    }

    return render(request, "teachers/record_mark.html", context)


# ============================================================
# Record Attendance
# ============================================================
@login_required(login_url="/portal/login/")
def record_attendance(request):
    """Allows a teacher to record or update attendance."""
    if not hasattr(request.user, "role") or request.user.role != "teacher":
        messages.error(request, "You are not authorized to perform this action.")
        return redirect("/portal/login/")

    if request.method == "POST":
        student_id = request.POST.get("student")
        term_id = request.POST.get("term")
        status = (request.POST.get("status") or "").lower()

        student = get_object_or_404(Student, id=student_id)
        term = get_object_or_404(Term, id=term_id)
        today = timezone.localdate()

        AttendanceRecord.objects.update_or_create(
            student=student,
            term=term,
            date=today,
            defaults={"status": status, "recorded_by": request.user},
        )

        messages.success(request, "Attendance recorded successfully!")
        return redirect("teacher_dashboard")

    assignments = TeachingAssignment.objects.filter(teacher=request.user)
    students = Student.objects.filter(
        classroom__in=assignments.values_list("classroom_id", flat=True)
    ).distinct()
    terms = Term.objects.all()

    context = {
        "students": students,
        "terms": terms,
        "teacher": {"assignments": assignments},
    }

    return render(request, "teachers/record_attendance.html", context)


# ============================================================
# AJAX: Get Students by Classroom
# ============================================================
@login_required(login_url="/portal/login/")
def get_students_by_classroom(request):
    """Returns a list of students in the selected classroom."""
    classroom_id = request.GET.get("classroom_id")
    if not classroom_id:
        return JsonResponse({"error": "Missing classroom ID"}, status=400)

    teacher_assignments = TeachingAssignment.objects.filter(teacher=request.user)
    allowed_classrooms = teacher_assignments.values_list("classroom_id", flat=True)

    if int(classroom_id) not in allowed_classrooms:
        return JsonResponse({"error": "Unauthorized classroom"}, status=403)

    students = Student.objects.filter(
        classroom_id=classroom_id
    ).select_related("user").values("id", "user__first_name", "user__last_name")

    student_list = [
        {"id": s["id"], "name": f"{s['user__first_name']} {s['user__last_name']}".strip()}
        for s in students
    ]

    return JsonResponse({"students": student_list})


# ============================================================
# AJAX: Get Live Dashboard Data (for charts)
# ============================================================
@login_required(login_url="/portal/login/")
def get_dashboard_data(request):
    """Returns up-to-date dashboard data for charts."""
    teacher = request.user
    if not hasattr(teacher, "role") or teacher.role != "teacher":
        return JsonResponse({"error": "Unauthorized"}, status=403)

    homeroom_class = Classroom.objects.filter(homeroom_teacher=teacher).first()
    is_homeroom_teacher = homeroom_class is not None
    data = {}

    # =========================================================
    # 🏠 HOMEROOM TEACHER
    # =========================================================
    if is_homeroom_teacher:
        classroom = homeroom_class
        marks = Mark.objects.filter(student__classroom=classroom)
        subject_stats = (
            marks.values("assignment__subject__name")
            .annotate(
                avg_score=Avg("score"),
                max_score=Max("score"),
                min_score=Min("score"),
            )
            .order_by("assignment__subject__name")
        )

        attendance = AttendanceRecord.objects.filter(student__classroom=classroom)
        total_present = attendance.filter(status="present").count()
        total_absent = attendance.filter(status="absent").count()
        total_late = attendance.filter(status="late").count()
        total_records = attendance.count() or 1

        attendance_data = {
            "present": total_present,
            "absent": total_absent,
            "late": total_late,
            "present_pct": round((total_present / total_records) * 100, 1),
            "absent_pct": round((total_absent / total_records) * 100, 1),
            "late_pct": round((total_late / total_records) * 100, 1),
        }

        students = Student.objects.filter(classroom=classroom)
        fee_percentages = []
        for s in students:
            total_paid = Payment.objects.filter(student=s).aggregate(Sum("amount"))[
                "amount__sum"
            ] or Decimal("0.00")
            fee_balance = s.fee_balance or Decimal("0.00")
            total_due = total_paid + fee_balance
            if total_due > 0:
                completion = (total_paid / total_due) * 100
                fee_percentages.append(completion)
        avg_completion = (
            round(sum(fee_percentages) / len(fee_percentages), 1)
            if fee_percentages
            else 0.0
        )

        data = {
            "role": "homeroom",
            "classroom": classroom.name,
            "academic": list(subject_stats),
            "attendance": attendance_data,
            "fees": {
                "avg_completion": avg_completion,
                "student_count": students.count(),
            },
        }

    # =========================================================
    # 📚 REGULAR TEACHER
    # =========================================================
    else:
        assignments = TeachingAssignment.objects.filter(teacher=teacher).select_related(
            "subject", "classroom"
        )
        class_subject_data = []
        for a in assignments:
            marks = Mark.objects.filter(assignment=a)
            if marks.exists():
                class_subject_data.append(
                    {
                        "classroom": a.classroom.name,
                        "subject": a.subject.name,
                        "avg_score": round(marks.aggregate(Avg("score"))["score__avg"], 1),
                        "max_score": marks.aggregate(Max("score"))["score__max"],
                        "min_score": marks.aggregate(Min("score"))["score__min"],
                        "count": marks.count(),
                    }
                )

        data = {"role": "regular", "academic": class_subject_data}

    return JsonResponse(data, safe=False)
