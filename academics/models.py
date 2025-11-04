from django.db import models
from users.models import User
from django.core.exceptions import ValidationError


class AcademicYear(models.Model):
    name = models.CharField(max_length=20, unique=True)   # e.g., "2025"
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Term(models.Model):
    year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="terms")
    name = models.CharField(max_length=50)  # e.g., "Term 1"
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("year", "name")

    def __str__(self):
        return f"{self.year.name} - {self.name}"


class Classroom(models.Model):
    name = models.CharField(max_length=50, unique=True)   # e.g., "Grade 8A"
    homeroom_teacher = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'role': 'teacher'},
        related_name="classrooms"
    )

    def __str__(self):
        return self.name


class Subject(models.Model):
    code = models.CharField(max_length=20, unique=True)   # e.g., "MATH"
    name = models.CharField(max_length=100, unique=True)  # e.g., "Mathematics"
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class TeachingAssignment(models.Model):
    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'teacher'},
        related_name="teaching_assignments"
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    term = models.ForeignKey(Term, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("teacher", "subject", "classroom", "term")

    def __str__(self):
        return f"{self.teacher.username} teaches {self.subject.name} in {self.classroom.name} ({self.term})"


class AttendanceRecord(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late','Late'),
    ]

    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name="attendance_records"
    )
    # ✅ auto-fill the date to fix NOT NULL error
    date = models.DateField(auto_now_add=True)
    term = models.ForeignKey(
        Term,
        on_delete=models.CASCADE,
        related_name="attendance_records"
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'role': 'teacher'},
        related_name="attendance_marked"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student", "date", "term")

    def __str__(self):
        return f"{self.student.user.username} - {self.date} - {self.status}"

    def clean(self):
        """Ensure teacher can only mark attendance for students in their assigned classrooms"""
        if self.recorded_by and self.student.classroom:
            from .models import TeachingAssignment
            valid_assignments = TeachingAssignment.objects.filter(
                teacher=self.recorded_by,
                classroom=self.student.classroom,
                term=self.term
            )
            if not valid_assignments.exists():
                raise ValidationError(
                    f"{self.recorded_by.username} is not assigned to {self.student.classroom} for {self.term}"
                )


class Mark(models.Model):
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name="marks"
    )
    # ✅ keep assignment-based design
    assignment = models.ForeignKey(
        TeachingAssignment,
        on_delete=models.CASCADE,
        related_name="marks"
    )
    term = models.ForeignKey(
        Term,
        on_delete=models.CASCADE,
        related_name="marks"
    )
    score = models.DecimalField(max_digits=5, decimal_places=2)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=100)

    recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'role': 'teacher'},
        related_name="marks_recorded"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student", "assignment", "term")

    def __str__(self):
        return f"{self.student.user.username} - {self.assignment.subject.name} ({self.term}): {self.score}/{self.max_score}"

    def clean(self):
        """Validate that only assigned teacher can record marks for their subject/classroom"""
        if self.recorded_by:
            if self.assignment.teacher != self.recorded_by:
                raise ValidationError(
                    f"{self.recorded_by.username} is not assigned to teach {self.assignment.subject} "
                    f"in {self.assignment.classroom} for {self.term}"
                )
            if self.student.classroom != self.assignment.classroom:
                raise ValidationError(
                    f"Student {self.student} is not in {self.assignment.classroom}"
                )
