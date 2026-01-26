from django.db import models
from django.utils import timezone


class MpesaPayment(models.Model):
    phone = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    mpesa_receipt = models.CharField(max_length=50, null=True, blank=True)
    transaction_date = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=50, default="Pending")
    checkout_request_id = models.CharField(max_length=100, null=True, blank=True)
    merchant_request_id = models.CharField(max_length=100, null=True, blank=True)

    def __str__(self):
        return f"{self.phone} - {self.amount} ({self.status})"
