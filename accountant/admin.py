from django.contrib import admin
from .models import Payment, FeeType, GradeFeeStructure, StudentFee


# ============================================================
# PAYMENT ADMIN
# ============================================================
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """
    Clean admin interface for recording payments.
    Only amount, student, and fee_type are editable.
    """
    list_display = ("student", "fee_type", "amount", "date", "recorded_by")
    list_filter = ("fee_type", "date", "recorded_by")
    search_fields = (
        "student__user__username",
        "student__admission_number",
        "fee_type__name",
        "recorded_by__username",
    )
    ordering = ("-date",)
    fields = ("student", "fee_type", "amount", "recorded_by")  # hide totals/balance


# ============================================================
# FEE TYPE ADMIN
# ============================================================
@admin.register(FeeType)
class FeeTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "is_compulsory")
    list_filter = ("is_compulsory",)
    search_fields = ("name",)
    ordering = ("name",)


# ============================================================
# GRADE FEE STRUCTURE ADMIN
# ============================================================
@admin.register(GradeFeeStructure)
class GradeFeeStructureAdmin(admin.ModelAdmin):
    list_display = ("classroom", "fee_type", "amount")
    list_filter = ("classroom", "fee_type")
    search_fields = ("classroom__name", "fee_type__name")
    ordering = ("classroom", "fee_type")


# ============================================================
# STUDENT FEE ADMIN
# ============================================================
@admin.register(StudentFee)
class StudentFeeAdmin(admin.ModelAdmin):
    list_display = ("student", "fee_type", "total_amount", "amount_paid", "balance")
    list_filter = ("fee_type", "student__classroom")
    search_fields = (
        "student__user__username",
        "student__admission_number",
        "fee_type__name",
    )
    ordering = ("student", "fee_type")
    readonly_fields = ("total_amount", "amount_paid", "balance")
