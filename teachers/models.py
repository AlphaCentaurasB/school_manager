from django.db import models
from users.models import User
from academics.models import Subject


class Teacher(models.Model):
    """
    Represents a teacher profile linked to a User account.
    Teachers can be connected to multiple subjects,
    while actual teaching relationships per classroom/term
    are defined through TeachingAssignment in the academics app.
    """

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="teacher_profile",
        limit_choices_to={"role": "teacher"}
    )

    subjects = models.ManyToManyField(
        Subject,
        blank=True,
        related_name="teachers"
    )

    qualification = models.CharField(max_length=150, blank=True)
    hire_date = models.DateField(null=True, blank=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    contact_number = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user__username"]
        verbose_name = "Teacher"
        verbose_name_plural = "Teachers"

    def __str__(self):
        subject_names = ", ".join([s.name for s in self.subjects.all()]) or "No Subjects"
        return f"{self.user.username} ({subject_names})"
