# ================================
# timetable/views.py (FULL)
# ================================
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

from academics.models import Classroom, Term
from .forms import GradeDurationForm, SchoolDayConfigForm, SubjectRequirementForm
from .models import Lesson, PeriodSlot, GradeLessonSetting, SchoolDayConfig, SubjectRequirement, DAYS
from .utils import generate_timetable_for_classroom


# ------------------------------------------------------------
# Admin Home — List Classes + Terms
# ------------------------------------------------------------
@login_required(login_url="/portal/login/")
def timetable_admin_home(request):
    classes = Classroom.objects.all().order_by("name")
    terms = Term.objects.all().order_by("-is_active", "-start_date")
    return render(
        request,
        "timetable/admin_home.html",
        {"classes": classes, "terms": terms},
    )


# ------------------------------------------------------------
# Configure classroom: durations, daily schedules, weekly requirements
# ------------------------------------------------------------
@login_required(login_url="/portal/login/")
def configure_classroom(request, classroom_id):
    classroom = get_object_or_404(Classroom, id=classroom_id)

    # ---- Lesson Duration ----
    setting, _ = GradeLessonSetting.objects.get_or_create(classroom=classroom)
    if request.method == "POST" and request.POST.get("_duration"):
        form = GradeDurationForm(request.POST, instance=setting)
        if form.is_valid():
            form.save()
            messages.success(request, "Lesson duration saved successfully.")
            return redirect("configure_classroom", classroom_id=classroom.id)
    else:
        form = GradeDurationForm(instance=setting)

    # ---- Day Config Forms ----
    day_forms = []
    for d, label in DAYS:
        cfg, _ = SchoolDayConfig.objects.get_or_create(classroom=classroom, day_of_week=d)
        if request.method == "POST" and request.POST.get(f"_day_{d}"):
            df = SchoolDayConfigForm(request.POST, instance=cfg, prefix=f"day{d}")
            if df.is_valid():
                df.save()
                messages.success(request, f"Saved {label} schedule.")
                return redirect("configure_classroom", classroom_id=classroom.id)
        else:
            df = SchoolDayConfigForm(instance=cfg, prefix=f"day{d}")
        day_forms.append((label, df))

    # ---- Subject Weekly Requirements ----
    req_form = SubjectRequirementForm(request.POST or None)

    if request.method == "POST" and request.POST.get("_add_req"):
        if req_form.is_valid():
            req_form.save()
            messages.success(request, "Subject requirement added.")
            return redirect("configure_classroom", classroom_id=classroom.id)

    reqs = SubjectRequirement.objects.filter(classroom=classroom).select_related("subject")

    return render(
        request,
        "timetable/configure_classroom.html",
        {
            "classroom": classroom,
            "duration_form": form,
            "day_forms": day_forms,
            "req_form": req_form,
            "requirements": reqs,
        },
    )


# ------------------------------------------------------------
# Generate timetable for a classroom + term
# ------------------------------------------------------------
@login_required(login_url="/portal/login/")
def generate_classroom_timetable(request, classroom_id):
    classroom = get_object_or_404(Classroom, id=classroom_id)
    term_id = request.POST.get("term") or request.GET.get("term")
    term = get_object_or_404(Term, id=term_id)

    result = generate_timetable_for_classroom(term=term, classroom=classroom)
    unplaced = result.get("unplaced", {})

    if any(unplaced.values()):
        messages.warning(
            request,
            "Some subjects still have unmet weekly lesson counts. Scroll below to view.",
        )
    else:
        messages.success(request, "Timetable generated successfully!")

    return redirect(reverse("view_class_timetable", args=[classroom.id]) + f"?term={term.id}")


# ------------------------------------------------------------
# View timetable for a class (Mon–Fri grid)
# ------------------------------------------------------------
@login_required(login_url="/portal/login/")
def view_class_timetable(request, classroom_id):
    classroom = get_object_or_404(Classroom, id=classroom_id)
    term_id = request.GET.get("term")
    term = get_object_or_404(Term, id=term_id) if term_id else Term.objects.filter(is_active=True).first()

    slots = PeriodSlot.objects.filter(classroom=classroom).order_by("day_of_week", "index")
    lessons = (
        Lesson.objects.filter(classroom=classroom, term=term)
        .select_related("assignment__subject", "assignment__teacher", "period")
        .order_by("period__day_of_week", "period__index")
    )

    # Build dictionary: day -> index -> lesson
    grid = {d: {} for d, _ in DAYS}
    for s in slots:
        grid[s.day_of_week][s.index] = None

    for l in lessons:
        grid[l.period.day_of_week][l.period.index] = l

    return render(
        request,
        "timetable/view_class_timetable.html",
        {
            "classroom": classroom,
            "term": term,
            "grid": grid,
            "days": DAYS,
            "slots": slots,
        },
    )


# ------------------------------------------------------------
# Teacher view — My timetable
# ------------------------------------------------------------
@login_required(login_url="/portal/login/")
def my_teacher_timetable(request):
    teacher = request.user
    lessons = (
        Lesson.objects.filter(assignment__teacher=teacher)
        .select_related("classroom", "period", "assignment__subject", "term")
        .order_by("term", "period__day_of_week", "period__index")
    )

    return render(
        request,
        "timetable/my_teacher_timetable.html",
        {"lessons": lessons, "days": DAYS},
    )


# ------------------------------------------------------------
# Student view — Redirect to their class timetable
# ------------------------------------------------------------
@login_required(login_url="/portal/login/")
def my_student_timetable(request):
    user = request.user

    # Student must belong to a classroom
    classroom = getattr(getattr(user, "student_profile", None), "classroom", None)
    if not classroom:
        messages.error(request, "Your account is not linked to a classroom.")
        return redirect("/")

    term = Term.objects.filter(is_active=True).first()
    if not term:
        messages.error(request, "No active term set.")
        return redirect("/")

    return redirect(reverse("view_class_timetable", args=[classroom.id]) + f"?term={term.id}")