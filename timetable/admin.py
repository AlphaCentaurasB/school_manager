# ================================
# timetable/admin.py (FULL)
# ================================
from __future__ import annotations

from django.contrib import admin

from .models import (
    GradeLessonSetting,
    SchoolDayConfig,
    SubjectRequirement,
    PeriodSlot,
    Lesson,
    TimetableGenerationRun,
)


# ------------------------------------------------------------
# GradeLessonSetting admin
# ------------------------------------------------------------
@admin.register(GradeLessonSetting)
class GradeLessonSettingAdmin(admin.ModelAdmin):
    list_display = ("classroom", "lesson_duration")
    list_filter = ("lesson_duration",)
    search_fields = ("classroom__name",)


# ------------------------------------------------------------
# SchoolDayConfig admin
# ------------------------------------------------------------
@admin.register(SchoolDayConfig)
class SchoolDayConfigAdmin(admin.ModelAdmin):
    list_display = (
        "classroom",
        "day_of_week",
        "start_time",
        "end_time",
        "short_break_start",
        "short_break_end",
        "lunch_start",
        "lunch_end",
    )
    list_filter = ("classroom", "day_of_week")
    search_fields = ("classroom__name",)


# ------------------------------------------------------------
# SubjectRequirement admin
# ------------------------------------------------------------
@admin.register(SubjectRequirement)
class SubjectRequirementAdmin(admin.ModelAdmin):
    list_display = (
        "classroom",
        "subject",
        "lessons_per_week",
        "allow_double",
        "priority",
    )
    list_filter = ("classroom", "subject", "allow_double")
    search_fields = ("classroom__name", "subject__name")


# ------------------------------------------------------------
# PeriodSlot admin
# ------------------------------------------------------------
@admin.register(PeriodSlot)
class PeriodSlotAdmin(admin.ModelAdmin):
    list_display = (
        "classroom",
        "day_of_week",
        "index",
        "start_time",
        "end_time",
    )
    list_filter = ("classroom", "day_of_week")
    search_fields = ("classroom__name",)


# ------------------------------------------------------------
# Lesson admin
# ------------------------------------------------------------
@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = (
        "classroom",
        "term",
        "get_day",
        "get_period_index",
        "get_time_range",
        "get_subject",
        "get_teacher",
        "double_group_id",
    )
    list_filter = ("term", "classroom", "period__day_of_week")
    search_fields = (
        "assignment__subject__name",
        "assignment__teacher__username",
        "classroom__name",
    )

    # Helpers for admin list display
    def get_day(self, obj):
        return obj.period.get_day_of_week_display()
    get_day.short_description = "Day"

    def get_period_index(self, obj):
        return obj.period.index
    get_period_index.short_description = "Period"

    def get_time_range(self, obj):
        return f"{obj.period.start_time.strftime('%H:%M')}–{obj.period.end_time.strftime('%H:%M')}"
    get_time_range.short_description = "Time"

    def get_subject(self, obj):
        return obj.assignment.subject.name
    get_subject.short_description = "Subject"

    def get_teacher(self, obj):
        return obj.assignment.teacher
    get_teacher.short_description = "Teacher"


# ------------------------------------------------------------
# TimetableGenerationRun admin
# ------------------------------------------------------------
@admin.register(TimetableGenerationRun)
class TimetableGenerationRunAdmin(admin.ModelAdmin):
    list_display = ("id", "classroom", "term", "created_at")
    list_filter = ("classroom", "term")