# ============================================================
# accountant/signals.py — Student/Structure sync
# ============================================================

from decimal import Decimal
from django.db.models.signals import post_save
from django.dispatch import receiver

from students.models import Student
from .models import GradeFeeStructure, StudentFee


@receiver(post_save, sender=Student)
def auto_create_student_fees(sender, instance, created, **kwargs):
    """
    Ensure StudentFee exists for every fee type in the student's classroom,
    align totals to structure, recompute balance skeleton (amount_paid recomputed in views).
    """
    if not instance.classroom:
        return

    structures = GradeFeeStructure.objects.filter(classroom=instance.classroom)
    for gf in structures:
        sf, created_sf = StudentFee.objects.get_or_create(
            student=instance,
            fee_type=gf.fee_type,
            defaults={
                "total_amount": gf.amount,
                "amount_paid": Decimal("0.00"),
                "balance": gf.amount,
            },
        )
        if not created_sf and sf.total_amount != gf.amount:
            sf.total_amount = gf.amount
            sf.balance = Decimal(sf.total_amount) - Decimal(sf.amount_paid or 0)
            sf.save(update_fields=["total_amount", "balance"])


@receiver(post_save, sender=GradeFeeStructure)
def sync_student_fees_on_structure_change(sender, instance, created, **kwargs):
    """
    When a grade's fee structure changes, ensure all students in that classroom
    have aligned StudentFee rows and updated totals/balances.
    """
    classroom = instance.classroom
    fee_type = instance.fee_type
    amount = instance.amount

    students = Student.objects.filter(classroom=classroom)
    for student in students:
        sf, _ = StudentFee.objects.get_or_create(
            student=student,
            fee_type=fee_type,
            defaults={
                "total_amount": amount,
                "amount_paid": Decimal("0.00"),
                "balance": amount,
            },
        )
        if sf.total_amount != amount:
            sf.total_amount = amount
            sf.balance = Decimal(sf.total_amount) - Decimal(sf.amount_paid or 0)
            sf.save(update_fields=["total_amount", "balance"])
