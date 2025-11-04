from django.contrib import admin
from .models import AcademicYear, Term, Classroom, Subject, TeachingAssignment, AttendanceRecord, Mark

@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Term)
class TermAdmin(admin.ModelAdmin):
    list_display = ("name", "year", "start_date", "end_date", "is_active")
    list_filter = ("year", "is_active")
    search_fields = ("name",)


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ("name", "homeroom_teacher")
    search_fields = ("name",)
    autocomplete_fields = ("homeroom_teacher",)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(TeachingAssignment)
class TeachingAssignmentAdmin(admin.ModelAdmin):
    list_display = ("teacher", "subject", "classroom", "term")
    list_filter = ("term", "classroom", "subject")
    search_fields = ("teacher__username", "subject__name", "classroom__name")
    autocomplete_fields = ("teacher", "subject", "classroom", "term")


# ✅ Attendance admin goes at the bottom
@admin.register(AttendanceRecord)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("student", "date", "term", "status", "recorded_by")
    list_filter = ("term", "status", "date")
    search_fields = ("student__user__username", "student__admission_number")
    autocomplete_fields = ("student", "term", "recorded_by")

    def save_model(self, request, obj, form, change):
        obj.full_clean()  # triggers clean() validation in the model
        super().save_model(request, obj, form, change)
@admin.register(Mark)
class MarkAdmin(admin.ModelAdmin):
    list_display = ("student", "assignment", "term", "score", "max_score", "recorded_by")
    list_filter = ("term", "assignment__subject", "assignment__classroom")
    search_fields = ("student__user__username", "assignment__subject__name", "assignment__classroom__name")
    autocomplete_fields = ("student", "assignment", "term", "recorded_by")

    def save_model(self, request, obj, form, change):
        obj.full_clean()  # enforce validation from clean()
        super().save_model(request, obj, form, change)

