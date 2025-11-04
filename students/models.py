from django.db import models
from users.models import User
from academics.models import Classroom


class Student(models.Model):
    """
    Represents an individual student.
    Each student is linked one-to-one with a User account.
    """

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
        limit_choices_to={"role": "student"}
    )

    admission_number = models.CharField(max_length=50, unique=True)
    classroom = models.ForeignKey(
        Classroom,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="students"
    )

    date_of_birth = models.DateField(null=True, blank=True)
    guardian_name = models.CharField(max_length=100, blank=True)
    guardian_contact = models.CharField(max_length=20, blank=True)

    # Financial details
    fee_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["admission_number"]
        verbose_name = "Student"
        verbose_name_plural = "Students"

    def __str__(self):
        name = self.user.username if self.user else "Unlinked User"
        return f"{name} ({self.admission_number})"
