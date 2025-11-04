# ============================================================
# accountant/models.py (Duplicate-safe + Decimal-safe + Priority + Auto-allocation safe)
# ============================================================

from decimal import Decimal
from django.db import models
from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.db.models.signals import post_save
from django.dispatch import receiver

from students.models import Student
from academics.models import Term, Classroom

User = get_user_model()


# ------------------------------
# FeeType
# ------------------------------
class FeeType(models.Model):
    name = models.CharField(max_length=100)
    is_compulsory = models.BooleanField(default=True)

    # Priority: lower number = paid first during auto-allocation
    priority = models.PositiveIntegerField(
        default=1,
        help_text="Lower numbers get paid first in auto-allocation."
    )

    class Meta:
        ordering = ["priority", "name"]

    def __str__(self):
        return f"{self.name}"


# ------------------------------
# GradeFeeStructure
# ------------------------------
class GradeFeeStructure(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    fee_type = models.ForeignKey(FeeType, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.classroom} - {self.fee_type}"


# ------------------------------
# Payment (term-aware)
# ------------------------------
class Payment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)

    # NOTE:
    # - For manual payments, fee_type is set.
    # - For auto-allocation entries, fee_type is intentionally left NULL.
    fee_type = models.ForeignKey(
        FeeType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Leave blank for auto-allocation payments."
    )

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    term = models.ForeignKey(
        Term, on_delete=models.SET_NULL, null=True, blank=True, related_name="payments"
    )

    def __str__(self):
        label = self.fee_type.name if self.fee_type else "Auto"
        # be robust if user object is missing names
        uname = getattr(self.student.user, "username", str(self.student_id))
        return f"{uname} - {self.amount} ({label})"


# ------------------------------
# StudentFee (one row per student+fee_type)
# ------------------------------
class StudentFee(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    fee_type = models.ForeignKey(FeeType, on_delete=models.CASCADE)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        # Prevent duplicate entries for same student + fee type
        unique_together = ("student", "fee_type")

    def __str__(self):
        uname = getattr(self.student.user, "username", str(self.student_id))
        return f"{uname} - {self.fee_type.name}"

    def update_balance(self):
        """Recalculate and save balance."""
        self.balance = Decimal(self.total_amount or 0) - Decimal(self.amount_paid or 0)
        self.save(update_fields=["balance"])


# ============================================================
# SIGNAL: keep StudentFee consistent after a new *manual* Payment
# (We intentionally SKIP auto-allocation payments where fee_type is NULL)
# ============================================================
@receiver(post_save, sender=Payment)
def update_student_fee_details(sender, instance, created, **kwargs):
    """
    When a *manual* payment is recorded (fee_type is set), update or create the
    corresponding StudentFee row and keep balances consistent.

    IMPORTANT:
    - Auto-allocation payments (fee_type=None) are handled in accountant.utils.auto_allocate_payment
      and MUST be ignored here to avoid creating StudentFee rows without a fee_type and to
      prevent recursion/infinite loops.
    """
    if not created:
        return

    # 👉 Skip auto-allocation payments
    if instance.fee_type is None:
        return

    student = instance.student
    fee_type = instance.fee_type
    add_amount = Decimal(instance.amount or 0)

    # 1) Derive total due from the grade fee structure (if defined)
    grade_structure = GradeFeeStructure.objects.filter(
        classroom=student.classroom, fee_type=fee_type
    ).first()
    total_due = Decimal(grade_structure.amount if grade_structure else 0)

    # 2) Ensure a single StudentFee row per (student, fee_type)
    duplicates = StudentFee.objects.filter(student=student, fee_type=fee_type).order_by("id")
    if duplicates.count() > 1:
        primary = duplicates.first()
        extra_paid = duplicates.exclude(id=primary.id).aggregate(t=Sum("amount_paid"))["t"] or Decimal("0.00")
        extra_due = duplicates.exclude(id=primary.id).aggregate(t=Sum("total_amount"))["t"] or Decimal("0.00")
        primary.amount_paid += Decimal(extra_paid)
        if extra_due > primary.total_amount:
            primary.total_amount = extra_due
        primary.balance = primary.total_amount - primary.amount_paid
        primary.save()
        duplicates.exclude(id=primary.id).delete()
        student_fee = primary
    else:
        student_fee = duplicates.first()
        if not student_fee:
            student_fee = StudentFee(student=student, fee_type=fee_type)

    # 3) Update StudentFee with this manual payment
    student_fee.total_amount = total_due
    student_fee.amount_paid = Decimal(student_fee.amount_paid or 0) + add_amount
    student_fee.balance = Decimal(student_fee.total_amount or 0) - Decimal(student_fee.amount_paid or 0)
    student_fee.save()

    # 4) Update student's overall balance
    total_balance = (
        StudentFee.objects.filter(student=student).aggregate(t=Sum("balance"))["t"]
        or Decimal("0.00")
    )
    # Some projects store fee_balance on Student; update only if present
    if hasattr(student, "fee_balance"):
        student.fee_balance = total_balance
        student.save(update_fields=["fee_balance"])
