from decimal import Decimal
from django.db import transaction  # <--- This is the import required for @transaction.atomic
from django.db.models import Sum
from django.db.models.signals import post_save
from .models import StudentFee, FeeType, GradeFeeStructure, Payment
from students.models import Student
from academics.models import Term

@transaction.atomic  # <--- Uses the import from Line 2
def auto_allocate_payment(student, amount, recorded_by=None):
    """
    Automatically distribute a lump-sum payment across all fee types
    for the given student, following accountant-defined priority order.
    Now includes "Looping" logic to handle overpayments (Credit Cycles).
    """
    remaining = Decimal(amount or 0)

    # Prevent recursive triggers during internal updates
    post_save_receivers = post_save.receivers.copy()
    post_save.receivers = []

    try:
        # 1. Ensure all StudentFee entries exist for the student's classroom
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

        # 2. Get fees ordered by priority
        fees = (
            StudentFee.objects
            .filter(student=student)
            .select_related("fee_type")
            .order_by("fee_type__priority")
        )

        active_term = Term.objects.filter(is_active=True).first()

        # Safety break to prevent infinite loops
        max_loops = 100 
        loop_count = 0

        # LOOP: Allocate payment (and re-loop if money remains for overpayment)
        while remaining > 0 and loop_count < max_loops:
            loop_count += 1
            progress_made = False 

            for fee in fees:
                if remaining <= 0:
                    break

                # Skip fees with 0 cost
                if fee.total_amount == 0:
                    continue

                # Calculate how many "cycles" (terms) have been paid so far
                cycles_paid = fee.amount_paid // fee.total_amount
                
                # The target is the NEXT cycle cap
                target_amount = (cycles_paid + 1) * fee.total_amount
                
                # Calculate what is needed to finish this specific cycle
                due = target_amount - fee.amount_paid

                # If due is 0, move to next cycle
                if due <= 0:
                    due = fee.total_amount

                # ALLOCATE
                pay_here = min(remaining, due)
                
                if pay_here > 0:
                    # Update StudentFee
                    fee.amount_paid += pay_here
                    fee.balance = fee.total_amount - fee.amount_paid
                    fee.save(update_fields=["amount_paid", "balance"])

                    # Create Traceable Payment Record
                    Payment.objects.create(
                        student=student,
                        fee_type=fee.fee_type,
                        amount=pay_here,
                        term=active_term,
                        recorded_by=recorded_by,
                    )

                    remaining -= pay_here
                    progress_made = True

            if not progress_made:
                break

        # Refresh overall student balance
        total_balance = (
            StudentFee.objects.filter(student=student).aggregate(t=Sum("balance"))["t"]
            or Decimal("0.00")
        )
    
        # Correct final balance
        corrected_balance = total_balance - remaining

        student.fee_balance = corrected_balance
        student.save(update_fields=["fee_balance"])

        return corrected_balance

    finally:
        post_save.receivers = post_save_receivers
    