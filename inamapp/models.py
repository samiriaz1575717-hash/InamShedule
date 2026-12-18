from django.db import models
from django.contrib.auth.models import User


class Timetable(models.Model):

    activity = models.CharField(max_length=200)

    date = models.DateField()

    start_time = models.TimeField()

    end_time = models.TimeField()

    status = models.CharField(
        max_length=20,
        choices=[
            ('Busy', 'Busy'),
            ('Free', 'Free'),
        ],
        default='Busy'
    )

    description = models.TextField(blank=True)

    class Meta:
        verbose_name = "Daily Timetable Slot"
        verbose_name_plural = "Daily Timetable"

    def __str__(self):
        return self.activity


class Appointment(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    date = models.DateField()

    start_time = models.TimeField()

    end_time = models.TimeField()

    reason = models.TextField()

    is_paid = models.BooleanField(default=False)

    fee_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)

    payment_status = models.CharField(
        max_length=20,
        choices=[
            ('Not Required', 'Not Required'),
            ('Pending Payment', 'Pending Payment'),
            ('Paid', 'Paid'),
        ],
        default='Not Required'
    )

    status = models.CharField(
        max_length=20,
        choices=[
            ('Pending', 'Pending'),
            ('Approved', 'Approved'),
            ('Rejected', 'Rejected'),
        ],
        default='Pending'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    class Meta:
        verbose_name = "Appointment Request"
        verbose_name_plural = "Appointments"

    def __str__(self):
        kind = "Paid" if self.is_paid else "Free"
        return f"{self.user.username} - {self.date} ({kind})"