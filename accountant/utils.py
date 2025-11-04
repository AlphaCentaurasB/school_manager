from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.db.models.signals import post_save
from .models import StudentFee, FeeType, GradeFeeStructure, Payment
from students.models import Student
from academics.models import Term

@transaction.atomic
def auto_allocate_payment(student, amount, recorded_by=None):
    """
    Automatically distribute a lump-sum payment across all fee types
    for the given student, following accountant-defined priority order.
    Also creates individual Payment records per fee type for traceability.
    """
    remaining = Decimal(amount or 0)

    # Prevent recursive triggers during internal updates
    post_save_receivers = post_save.receivers.copy()
    post_save.receivers = []

    try:
        # Ensure all StudentFee entries exist for the student's classroom
        grade_fees = (
            GradeFeeStructure.objects
            .filter(classroom=student.classroom)
            .select_related("fee_type")
            .order_by("fee_type__priority")
        )
        for gf in grade_fees:
            StudentFee.objects.get_or_create(
                student=student,
                fee_type=gf.fee_type,
                defaults={
                    "total_amount": gf.amount,
                    "amount_paid": Decimal("0.00"),
                    "balance": gf.amount,
                },
            )

        # Allocate payment per fee type (priority order)
        fees = (
            StudentFee.objects
            .filter(student=student)
            .select_related("fee_type")
            .order_by("fee_type__priority")
        )

        active_term = Term.objects.filter(is_active=True).first()

        for fee in fees:
            due = Decimal(fee.total_amount) - Decimal(fee.amount_paid)
            if due <= 0:
                continue

            pay_here = min(remaining, due)
            if pay_here <= 0:
                break

            # Update StudentFee
            fee.amount_paid += pay_here
            fee.balance = fee.total_amount - fee.amount_paid
            fee.save(update_fields=["amount_paid", "balance"])

            # Create a Payment record per fee type for transparency
            Payment.objects.create(
                student=student,
                fee_type=fee.fee_type,
                amount=pay_here,
                term=active_term,
                recorded_by=recorded_by,
            )

            remaining -= pay_here

        # Refresh overall student balance
        total_balance = (
            StudentFee.objects.filter(student=student).aggregate(t=Sum("balance"))["t"]
            or Decimal("0.00")
        )
        student.fee_balance = total_balance
        student.save(update_fields=["fee_balance"])

        return remaining

    finally:
        post_save.receivers = post_save_receivers
