# ================================
# timetable/forms.py (FULL)
# ================================
from __future__ import annotations
from datetime import time

from django import forms

from .models import (
    GradeLessonSetting,
    SchoolDayConfig,
    SubjectRequirement,
)


# ---------------------------------
# GradeLessonSettingForm
# ---------------------------------
class GradeDurationForm(forms.ModelForm):
    class Meta:
        model = GradeLessonSetting
        fields = ["classroom", "lesson_duration"]
        widgets = {
            "classroom": forms.Select(attrs={"class": "form-select"}),
            "lesson_duration": forms.NumberInput(
                attrs={"class": "form-control", "min": 20, "step": 5}
            ),
        }

    def clean_lesson_duration(self):
        val = self.cleaned_data.get("lesson_duration")
        if not val or val < 20:
            raise forms.ValidationError("Lesson duration must be at least 20 minutes.")
        if val > 180:
            raise forms.ValidationError("Lesson duration cannot exceed 180 minutes.")
        return val


# ---------------------------------
# SchoolDayConfigForm
# ---------------------------------
class SchoolDayConfigForm(forms.ModelForm):
    class Meta:
        model = SchoolDayConfig
        fields = [
            "classroom",
            "day_of_week",
            "start_time",
            "end_time",
            "short_break_start",
            "short_break_end",
            "lunch_start",
            "lunch_end",
        ]
        widgets = {
            "classroom": forms.Select(attrs={"class": "form-select"}),
            "day_of_week": forms.Select(attrs={"class": "form-select"}),
            "start_time": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "end_time": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "short_break_start": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "short_break_end": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "lunch_start": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "lunch_end": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_time")
        end = cleaned.get("end_time")
        sb_s = cleaned.get("short_break_start")
        sb_e = cleaned.get("short_break_end")
        l_s = cleaned.get("lunch_start")
        l_e = cleaned.get("lunch_end")

        # Required bounds
        if start and end and start >= end:
            self.add_error("end_time", "End time must be after start time.")

        # Helper to check inside day window
        def inside(t: time) -> bool:
            return start <= t <= end if (start and end and t) else True

        # Short break checks
        if sb_s and not inside(sb_s):
            self.add_error("short_break_start", "Short break start must be within the school day.")
        if sb_e and not inside(sb_e):
            self.add_error("short_break_end", "Short break end must be within the school day.")
        if sb_s and sb_e and sb_s >= sb_e:
            self.add_error("short_break_end", "Short break end must be after its start.")

        # Lunch checks
        if l_s and not inside(l_s):
            self.add_error("lunch_start", "Lunch start must be within the school day.")
        if l_e and not inside(l_e):
            self.add_error("lunch_end", "Lunch end must be within the school day.")
        if l_s and l_e and l_s >= l_e:
            self.add_error("lunch_end", "Lunch end must be after its start.")

        # Overlap between short break and lunch
        if sb_s and sb_e and l_s and l_e:
            if (sb_s < l_e and l_s < sb_e):  # intervals overlap
                self.add_error("short_break_start", "Short break overlaps with lunch.")
                self.add_error("lunch_start", "Lunch overlaps with short break.")

        return cleaned


# ---------------------------------
# SubjectRequirementForm
# ---------------------------------
class SubjectRequirementForm(forms.ModelForm):
    class Meta:
        model = SubjectRequirement
        fields = ["classroom", "subject", "lessons_per_week", "allow_double", "priority"]
        widgets = {
            "classroom": forms.Select(attrs={"class": "form-select"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "lessons_per_week": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "allow_double": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "priority": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
        }

    def clean_lessons_per_week(self):
        val = self.cleaned_data.get("lessons_per_week")
        if not val or val < 1:
            raise forms.ValidationError("Lessons per week must be at least 1.")
        if val > 60:
            raise forms.ValidationError("Lessons per week is unrealistically high (max 60).")
        return val

    def clean_priority(self):
        val = self.cleaned_data.get("priority")
        if not val or val < 1:
            raise forms.ValidationError("Priority must be >= 1 (higher means earlier scheduling).")
        if val > 10:
            raise forms.ValidationError("Priority should be 1–10 (1=low, 10=high).")
        return val
