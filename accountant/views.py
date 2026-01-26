# ============================================================
# accountant/views.py — Synchronized, complete
# ============================================================

from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from students.models import Student
from academics.models import Classroom, Term
from .models import Payment, FeeType, GradeFeeStructure, StudentFee


# ---------------------------------------------
# Internal: recompute a student's fee breakdown
# ---------------------------------------------
def _recompute_student_fees(student):
    """
    Ensure StudentFee rows exist for all fee types configured in the student's classroom,
    align total_amount to GradeFeeStructure, recompute amount_paid from Payment, then balance.
    Also refresh student.fee_balance aggregate.
    """
    total_balance = Decimal("0.00")

    if student.classroom:
        structures = GradeFeeStructure.objects.filter(classroom=student.classroom)
        # Ensure existence & total alignment
        for gf in structures:
            sf, _ = StudentFee.objects.get_or_create(
                student=student,
                fee_type=gf.fee_type,
                defaults={
                    "total_amount": gf.amount,
                    "amount_paid": Decimal("0.00"),
                    "balance": gf.amount,
                },
            )
            if sf.total_amount != gf.amount:
                sf.total_amount = gf.amount
                sf.save(update_fields=["total_amount"])

    # Recompute amount_paid and balance from Payment
    sfs = StudentFee.objects.filter(student=student).select_related("fee_type")
    for sf in sfs:
        paid = (
            Payment.objects.filter(student=student, fee_type=sf.fee_type)
            .aggregate(t=Sum("amount"))["t"]
            or Decimal("0.00")
        )
        sf.amount_paid = paid
        sf.balance = Decimal(sf.total_amount or 0) - Decimal(paid)
        sf.save(update_fields=["amount_paid", "balance"])
        total_balance += sf.balance

    # Update student's global balance
    if hasattr(student, "fee_balance"):
        student.fee_balance = total_balance
        student.save(update_fields=["fee_balance"])


# ============================================================
# DASHBOARD
# ============================================================
@login_required(login_url="/portal/login/")
def accountant_dashboard(request):
    classrooms = Classroom.objects.all().order_by("name")
    fee_types = FeeType.objects.all().order_by("name")
    return render(
        request,
        "accountant/dashboard.html",
        {"classrooms": classrooms, "fee_types": fee_types},
    )


@login_required(login_url="/portal/login/")
def get_dashboard_data(request):
    """Return fresh aggregates for charts and tables on the dashboard."""
    grade_id = request.GET.get("grade_id")
    optional = request.GET.get("optional") == "true"

    students = Student.objects.select_related("classroom", "user")
    if grade_id:
        students = students.filter(classroom_id=grade_id)

    # Keep aggregates fresh
    for s in students:
        _recompute_student_fees(s)

    # Summary totals (respect the 'optional' filter like before)
    from django.db.models import F
    base_qs = StudentFee.objects
    if grade_id:
        base_qs = base_qs.filter(student__classroom_id=grade_id)
    if optional:
        base_qs = base_qs.filter(fee_type__is_compulsory=False)
    else:
        base_qs = base_qs.filter(fee_type__is_compulsory=True)

    fee_by_type = (
        base_qs.values(name=F("fee_type__name"))
        .annotate(total_due=Sum("total_amount"), total_paid=Sum("amount_paid"))
        .order_by("name")
    )

    grade_by_class = (
        base_qs.values(name=F("student__classroom__name"))
        .annotate(total_due=Sum("total_amount"), total_paid=Sum("amount_paid"))
        .order_by("name")
    )

    # Per-student rows (now include compulsory vs optional breakdown)
    student_rows = []
    total_due_all = Decimal("0.00")
    total_paid_all = Decimal("0.00")

    for s in students:
        # Compulsory & Optional slices
        comp_qs = StudentFee.objects.filter(student=s, fee_type__is_compulsory=True)
        opt_qs  = StudentFee.objects.filter(student=s, fee_type__is_compulsory=False)

        due_c = comp_qs.aggregate(t=Sum("total_amount"))["t"] or Decimal("0.00")
        due_o = opt_qs.aggregate(t=Sum("total_amount"))["t"] or Decimal("0.00")

        bal_c = comp_qs.aggregate(t=Sum("balance"))["t"] or Decimal("0.00")
        bal_o = opt_qs.aggregate(t=Sum("balance"))["t"] or Decimal("0.00")

        paid_c = due_c - bal_c
        paid_o = due_o - bal_o

        pct_c = round((float(paid_c) / float(due_c) * 100), 1) if due_c else 0.0
        pct_o = round((float(paid_o) / float(due_o) * 100), 1) if due_o else 0.0

        # Preserve existing 'optional' filter for overall summary cards
        if optional:
            due = due_o
            paid = paid_o
        else:
            due = due_c
            paid = paid_c

        bal = due - paid
        pct = round((float(paid) / float(due) * 100), 1) if due else 0.0

        student_rows.append({
            "id": s.id,
            "name": (getattr(s.user, "get_full_name", lambda: "")() or getattr(s.user, "username", "")),
            "admission_number": s.admission_number,
            "classroom": s.classroom.name if s.classroom else "-",

            # New split columns
            "total_due_c": float(due_c),
            "total_due_o": float(due_o),
            "balance_c": float(bal_c),
            "balance_o": float(bal_o),
            "pct_c": pct_c,
            "pct_o": pct_o,

            # Old combined columns (kept for compatibility; not used by table now)
            "total_due": float(due_c + due_o),
            "paid": float(paid_c + paid_o),
            "balance": float((due_c + due_o) - (paid_c + paid_o)),
            "percent": round(
                (float(paid_c + paid_o) / float(due_c + due_o) * 100), 1
            ) if (due_c + due_o) else 0.0,
        })

        total_due_all += due
        total_paid_all += paid

    pending_all = total_due_all - total_paid_all
    percent_cleared = round((float(total_paid_all) / float(total_due_all) * 100), 1) if total_due_all else 0.0

    return JsonResponse({
        "summary": {
            "total_due": float(total_due_all),
            "total_paid": float(total_paid_all),
            "pending": float(pending_all),
            "percent_cleared": percent_cleared,
        },
        "fee_by_type": list(fee_by_type),
        "grade_by_class": list(grade_by_class),
        "students": student_rows,
    })


# ============================================================
# PAYMENTS
# ============================================================
@login_required(login_url="/portal/login/")
def record_payment(request):
    classrooms = Classroom.objects.all().order_by("name")
    students = Student.objects.select_related("user", "classroom").all()
    fee_types = FeeType.objects.all().order_by("name")
    terms = Term.objects.all().order_by("id")

    # ✅ Added filter logic for grade and search
    grade = request.GET.get("grade")
    search_query = request.GET.get("search")

    if grade:
        students = students.filter(classroom_id=grade)

    if search_query:
        students = students.filter(
            Q(user__first_name__icontains=search_query)
            | Q(user__last_name__icontains=search_query)
            | Q(admission_number__icontains=search_query)
        )
    # ✅ End of added filter logic

    if request.method == "POST":
        student_id = request.POST.get("student")
        fee_type_id = request.POST.get("fee_type")
        term_id = request.POST.get("term")
        amount = request.POST.get("amount") or "0"

        try:
            student = get_object_or_404(Student, id=student_id)
            fee_type = get_object_or_404(FeeType, id=fee_type_id)
            term = Term.objects.filter(id=term_id).first()
            amount_val = Decimal(str(amount))

            Payment.objects.create(
                student=student,
                fee_type=fee_type,
                amount=amount_val,
                term=term,
                recorded_by=request.user,
            )

            _recompute_student_fees(student)
            messages.success(request, "Payment recorded successfully.")
            return redirect("record_payment")

        except Exception as e:
            messages.error(request, f"Error recording payment: {e}")

    return render(
        request,
        "accountant/record_payment.html",
        {
            "classrooms": classrooms,
            "students": students,
            "fee_types": fee_types,
            "terms": terms,
        },
    )

from decimal import Decimal
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from accountant.models import Payment
from students.models import Student
from academics.models import Term
from accountant.utils import auto_allocate_payment

from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.db.models import Sum

@login_required(login_url="/portal/login/")
@require_GET
def get_student_balance(request):
    admission = request.GET.get("admission")

    try:
        student = Student.objects.get(admission_number=admission)
    except Student.DoesNotExist:
        return JsonResponse({"exists": False}, status=404)

    # Compute student balance
    fees = StudentFee.objects.filter(student=student)
    balance = fees.aggregate(t=Sum("balance"))["t"] or 0

    return JsonResponse({
        "exists": True,
        "student": student.user.get_full_name(),
        "balance": float(balance)
    })


@login_required(login_url="/portal/login/")
def record_payment_auto(request):
    """
    Accountant version of the record payment view that automatically
    allocates lump-sum payments according to FeeType priority order.
    """
    context = {}
    context["fee_types"] = FeeType.objects.all().order_by('priority')
    if request.method == "POST":
        admission_number = request.POST.get("admission_number")
        amount = request.POST.get("amount")

        if not admission_number or not amount:
            messages.error(request, "Please provide both Admission Number and Amount.")
            return redirect("record_payment_auto")

        try:
            student = Student.objects.get(admission_number=admission_number)
        except Student.DoesNotExist:
            messages.error(request, f"No student found with admission number {admission_number}.")
            return redirect("record_payment_auto")

        try:
            amount_decimal = Decimal(amount)
        except Exception:
            messages.error(request, "Invalid amount value.")
            return redirect("record_payment_auto")

        # Determine the active term (if you have logic for this)
        term = Term.objects.filter(is_active=True).first()

        # Record the lump-sum payment (fee_type left blank intentionally)
        payment = Payment.objects.create(
            student=student,
            fee_type=None,   # 💡 key difference from manual allocation
            amount=amount_decimal,
            term=term,
            recorded_by=request.user,
        )

        # Auto-allocate based on priority
        new_balance = auto_allocate_payment(student, amount_decimal)
        if new_balance < 0:
            messages.info(
                request,
                f"Overpayment of KSh {abs(new_balance)} recorded."
            )
        elif new_balance > 0:
            messages.warning(
                request,
                f"Student still owes KSh {new_balance}."
            )
        else:
            messages.success(request, "Balance cleared.")


        return redirect("record_payment_auto")

    # If GET → show form
    return render(request, "accountant/record_payment_auto.html", context)


@login_required(login_url="/portal/login/")
def payment_history(request, student_id=None):
    classrooms = Classroom.objects.all().order_by("name")
    students = Student.objects.select_related("user", "classroom").all()
    payments = []

    if student_id:
        student = get_object_or_404(Student, id=student_id)
        _recompute_student_fees(student)
        payments = Payment.objects.filter(student=student).select_related("fee_type", "term")

    return render(
        request,
        "accountant/payment_history.html",
        {
            "classrooms": classrooms,
            "students": students,
            "payments": payments,
            "student_id": student_id,
        },
    )


@login_required(login_url="/portal/login/")
def modify_payment(request):
    classroom_id = request.GET.get("classroom")
    query = request.GET.get("q")

    classrooms = Classroom.objects.all().order_by("name")
    students = Student.objects.all().select_related("user", "classroom")

    if classroom_id:
        students = students.filter(classroom_id=classroom_id)
    if query:
        students = students.filter(
            Q(admission_number__icontains=query)
            | Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(user__username__icontains=query)
        )

    student_data = []
    for s in students:
        _recompute_student_fees(s)
        payments = Payment.objects.filter(student=s).select_related("fee_type", "term")
        student_data.append((s, payments))

    return render(
        request,
        "accountant/modify_payment.html",
        {
            "classrooms": classrooms,
            "student_data": student_data,
            "classroom_id": classroom_id,
            "query": query,
        },
    )


@login_required(login_url="/portal/login/")
def edit_payment(request, payment_id):
    payment = get_object_or_404(Payment, id=payment_id)

    if request.method == "POST":
        try:
            amount = Decimal(str(request.POST.get("amount")))
            fee_type_id = request.POST.get("fee_type")
            term_id = request.POST.get("term") or None

            if not fee_type_id:
                messages.error(request, "Fee type is required.")
                return redirect("modify_payment")

            payment.amount = amount
            payment.fee_type_id = fee_type_id
            payment.term_id = term_id
            payment.save()

            _recompute_student_fees(payment.student)
            messages.success(request, "Payment updated successfully.")
        except Exception as e:
            messages.error(request, f"Update failed: {e}")
        return redirect("modify_payment")

    fee_types = FeeType.objects.all().order_by("name")
    terms = Term.objects.all().order_by("id")
    return render(
        request,
        "accountant/edit_payment.html",
        {"payment": payment, "fee_types": fee_types, "terms": terms},
    )


@login_required(login_url="/portal/login/")
@require_POST
def delete_payment(request, payment_id):
    payment = get_object_or_404(Payment, id=payment_id)
    student = payment.student
    payment.delete()
    _recompute_student_fees(student)
    messages.success(request, "Payment deleted successfully.")
    return redirect("modify_payment")


# ============================================================
# STUDENT & GRADE PAGES
# ============================================================

@login_required(login_url="/portal/login/")
def student_fee_detail(request, student_id):
    from decimal import Decimal

    student = get_object_or_404(Student, id=student_id)

    # Refresh fee rows (does NOT touch fee_balance)
    _recompute_student_fees(student)
    student.refresh_from_db()

    # Get all StudentFee rows
    student_fees = StudentFee.objects.filter(student=student).select_related("fee_type")

    # Total due & paid for display only (not balance logic)
    total_due = student_fees.aggregate(t=Sum("total_amount"))["t"] or Decimal("0.00")
    total_paid = student_fees.aggregate(t=Sum("amount_paid"))["t"] or Decimal("0.00")

    # ---------------------------
    # TRUE BALANCE & OVERPAYMENT
    # ---------------------------
    net = student.fee_balance          # may be positive, zero, or negative

    if net > 0:
        actual_balance = net           # student owes money
        overpayment = Decimal("0.00")
    elif net < 0:
        actual_balance = Decimal("0.00")
        overpayment = abs(net)         # student overpaid
    else:
        # exactly zero
        actual_balance = Decimal("0.00")
        overpayment = Decimal("0.00")

    # ---------------------------
    # COMPULSORY vs OPTIONAL
    # ---------------------------

    compulsory = student_fees.filter(fee_type__is_compulsory=True)
    optional = student_fees.filter(fee_type__is_compulsory=False)

    total_due_c = compulsory.aggregate(t=Sum("total_amount"))["t"] or Decimal("0.00")
    total_paid_c = compulsory.aggregate(t=Sum("amount_paid"))["t"] or Decimal("0.00")
    balance_c = total_due_c - total_paid_c

    total_due_o = optional.aggregate(t=Sum("total_amount"))["t"] or Decimal("0.00")
    total_paid_o = optional.aggregate(t=Sum("amount_paid"))["t"] or Decimal("0.00")
    balance_o = total_due_o - total_paid_o

    # ---------------------------
    # RENDER
    # ---------------------------
    return render(
        request,
        "accountant/student_fee_detail.html",
        {
            "student": student,
            "student_fees": student_fees,

            # Overall
            "total_due": total_due,
            "total_paid": total_paid,

            # TRUE values (money owed vs overpaid)
            "actual_balance": actual_balance,
            "overpayment": overpayment,

            # Breakdown
            "total_due_c": total_due_c,
            "total_paid_c": total_paid_c,
            "balance_c": balance_c,

            "total_due_o": total_due_o,
            "total_paid_o": total_paid_o,
            "balance_o": balance_o,
        },
    )


@login_required(login_url="/portal/login/")
def grade_fee_summary(request, grade_id):
    """
    Simple grade summary: aggregates due/paid for students in this classroom.
    (Kept for backward compatibility with existing links.)
    """
    classroom = get_object_or_404(Classroom, id=grade_id)
    students = Student.objects.filter(classroom=classroom).select_related("user")
    for s in students:
        _recompute_student_fees(s)

    agg = StudentFee.objects.filter(student__classroom=classroom).aggregate(
        total_due=Sum("total_amount"), total_paid=Sum("amount_paid")
    )
    total_due = agg["total_due"] or Decimal("0.00")
    total_paid = agg["total_paid"] or Decimal("0.00")
    balance = total_due - total_paid
    return render(
        request,
        "accountant/grade_fee_summary.html",
        {"classroom": classroom, "total_due": total_due, "total_paid": total_paid, "balance": balance},
    )


# ============================================================
# FILTERS
# ============================================================
@login_required(login_url="/portal/login/")
def filter_by_percentage(request):
    """
    Filter students by percent paid threshold (?min=, ?max=).
    Returns the same dashboard view with a filtered list in context.
    """
    try:
        min_pct = float(request.GET.get("min", "0"))
        max_pct = float(request.GET.get("max", "100"))
    except ValueError:
        min_pct, max_pct = 0.0, 100.0

    students = Student.objects.select_related("classroom", "user").all()
    filtered = []

    for s in students:
        _recompute_student_fees(s)
        qs = StudentFee.objects.filter(student=s)
        due = qs.aggregate(t=Sum("total_amount"))["t"] or Decimal("0.00")
        paid = qs.aggregate(t=Sum("amount_paid"))["t"] or Decimal("0.00")
        pct = (float(paid) / float(due) * 100) if due else 0.0
        if min_pct <= pct <= max_pct:
            filtered.append((s, pct))

    classrooms = Classroom.objects.all().order_by("name")
    fee_types = FeeType.objects.all().order_by("name")
    return render(
        request,
        "accountant/dashboard.html",
        {"classrooms": classrooms, "fee_types": fee_types, "filtered": filtered, "min_pct": min_pct, "max_pct": max_pct},
    )
