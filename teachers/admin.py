from django.contrib import admin
from .models import Teacher


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("user", "get_subjects", "qualification", "hire_date", "salary")
    list_filter = ("subjects", "hire_date")
    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "qualification",
    )
    autocomplete_fields = ("user", "subjects")
    readonly_fields = ("created_at", "updated_at")

    def get_subjects(self, obj):
        """Show comma-separated subject names in admin list view."""
        subjects = obj.subjects.all()
        return ", ".join(s.name for s in subjects) if subjects.exists() else "No Subjects"
    get_subjects.short_description = "Subjects"
