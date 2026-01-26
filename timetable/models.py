# ================================
# timetable/models.py (FULL RESTORED VERSION)
# ================================
from __future__ import annotations
from datetime import time, timedelta
from typing import Optional

from django.db import models
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from academics.models import Classroom, Subject, Term, TeachingAssignment

User = get_user_model()

# ------------------------------
# Constants & helper functions
# ------------------------------
DAYS = (
    (0, "Monday"),
    (1, "Tuesday"),
    (2, "Wednesday"),
    (3, "Thursday"),
    (4, "Friday"),
)

def add_minutes(t: time, minutes: int) -> time:
    dt = timedelta(hours=t.hour, minutes=t.minute) + timedelta(minutes=minutes)
    total_minutes = int(dt.total_seconds() // 60)
    h, m = divmod(total_minutes, 60)
    h = h % 24
    return time(hour=h, minute=m)

# ------------------------------
# Per-classroom lesson duration
# ------------------------------
class GradeLessonSetting(models.Model):
    classroom = models.OneToOneField(
        Classroom, on_delete=models.CASCADE, related_name="lesson_setting"
    )
    lesson_duration = models.PositiveIntegerField(default=40)

    def __str__(self):
        return f"{self.classroom.name}: {self.lesson_duration} min"

# ------------------------------
# Daily time-bound configuration
# ------------------------------
class SchoolDayConfig(models.Model):
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="day_configs"
    )
    day_of_week = models.IntegerField(choices=DAYS)

    start_time = models.TimeField(default=time(8, 0))
    end_time = models.TimeField(default=time(16, 0))

    short_break_start = models.TimeField(default=time(10, 40))
    short_break_end = models.TimeField(default=time(11, 0))
    lunch_start = models.TimeField(default=time(13, 0))
    lunch_end = models.TimeField(default=time(14, 0))

    class Meta:
        unique_together = ("classroom", "day_of_week")
        ordering = ["classroom", "day_of_week"]

    def __str__(self):
        return f"{self.classroom.name} — {self.get_day_of_week_display()}"

    def breaks(self):
        return [
            (self.short_break_start, self.short_break_end),
            (self.lunch_start, self.lunch_end),
        ]

# ------------------------------
# Weekly subject requirements
# ------------------------------
class SubjectRequirement(models.Model):
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="subject_requirements"
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)

    lessons_per_week = models.PositiveIntegerField(default=5)
    allow_double = models.BooleanField(default=False)
    priority = models.PositiveIntegerField(default=3)

    class Meta:
        unique_together = ("classroom", "subject")
        ordering = ["classroom", "-allow_double", "priority", "subject__name"]

    def __str__(self):
        return f"{self.classroom.name}: {self.subject.name} ({self.lessons_per_week}/wk)"

# ------------------------------
# Period slots (auto-generated)
# ------------------------------
class PeriodSlot(models.Model):
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="period_slots"
    )
    day_of_week = models.IntegerField(choices=DAYS)
    index = models.PositiveIntegerField(help_text="1-based daily index")
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        unique_together = ("classroom", "day_of_week", "index")
        ordering = ["classroom", "day_of_week", "index"]

    def __str__(self):
        return (
            f"{self.classroom.name} {self.get_day_of_week_display()} P{self.index} "
            f"({self.start_time.strftime('%H:%M')}–{self.end_time.strftime('%H:%M')})"
        )

# ------------------------------
# Timetable generation tracking
# ------------------------------
class TimetableGenerationRun(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    term = models.ForeignKey(Term, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Run {self.id} — {self.classroom.name} — {self.term}"

# ------------------------------
# Scheduled lesson
# ------------------------------
class Lesson(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    term = models.ForeignKey(Term, on_delete=models.CASCADE)

    assignment = models.ForeignKey(
        TeachingAssignment, on_delete=models.CASCADE, related_name="lessons"
    )
    period = models.ForeignKey(
        PeriodSlot, on_delete=models.CASCADE, related_name="lessons"
    )

    double_group_id = models.CharField(max_length=32, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("term", "period", "assignment")
        ordering = ["term", "classroom", "period__day_of_week", "period__index"]

    def clean(self):
        if self.assignment.classroom_id != self.classroom_id:
            raise ValidationError("Lesson classroom must match assignment classroom.")

        if self.assignment.term_id != self.term_id:
            raise ValidationError("Lesson term must match assignment term.")

        overlapping = Lesson.objects.filter(
            term=self.term,
            period=self.period,
            assignment__teacher=self.assignment.teacher,
        ).exclude(pk=self.pk)

        if overlapping.exists():
            raise ValidationError("Teacher is already assigned in another classroom during this period.")

    def __str__(self):
        return (
            f"{self.classroom.name} {self.period.get_day_of_week_display()} P{self.period.index}: "
            f"{self.assignment.subject.name} / {self.assignment.teacher}"
        )