from django.contrib import admin
from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("admission_number", "get_username", "classroom", "fee_balance")
    list_filter = ("classroom",)
    search_fields = (
        "admission_number",
        "user__username",
        "user__first_name",
        "user__last_name",
    )
    autocomplete_fields = ("user", "classroom")
    readonly_fields = ("created_at", "updated_at")

    def get_username(self, obj):
        """Show username even if user is detached."""
        return obj.user.username if obj.user else "No User"
    get_username.short_description = "Username"
