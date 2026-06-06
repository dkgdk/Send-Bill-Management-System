"""
Accounts Models
===============
Custom User model extending Django's AbstractUser.
Mirrors the Odoo res.partner + res.users extensions.

Fields added:
- mobile         : Customer mobile number
- address        : Street address
- rate           : Per-unit price (e.g. Rs. per litre)
- regular_qty    : Default daily quantity (e.g. 2 litres/day)
- pay_based      : Daily or Monthly billing
- wallet         : Prepaid wallet balance
- start_date     : When delivery started
- compute_date   : Used to track last bill generation date
- status         : Whether customer is active (receiving deliveries)
- otp            : 6-digit OTP for mobile verification
- is_verified    : Whether mobile number is OTP-verified
- total_due      : Computed total pending payment
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Customer(AbstractUser):
    """
    Custom user model representing a customer (or admin).
    Inherits username, password, email, first_name, last_name from AbstractUser.
    """

    # ---- Contact Info ----
    mobile = models.CharField(max_length=15, blank=True, null=True, verbose_name="Mobile Number")
    address = models.TextField(blank=True, null=True, verbose_name="Address")
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)

    # ---- Delivery Settings ----
    rate = models.DecimalField(
        max_digits=8, decimal_places=2, default=0,
        verbose_name="Rate (₹ per unit)",
        help_text="Price per litre of milk"
    )
    regular_qty = models.DecimalField(
        max_digits=6, decimal_places=2, default=0,
        verbose_name="Daily Quantity (Litres)"
    )
    PAY_BASED_CHOICES = [
        ('daily', 'Daily'),
        ('monthly', 'Monthly'),
    ]
    pay_based = models.CharField(
        max_length=10, choices=PAY_BASED_CHOICES, default='daily',
        verbose_name="Payment Basis"
    )

    # ---- Wallet & Billing ----
    wallet = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name="Wallet Balance (₹)",
        help_text="Prepaid balance deducted daily"
    )
    start_date = models.DateTimeField(
        default=timezone.now,
        verbose_name="Delivery Start Date"
    )
    compute_date = models.DateTimeField(
        default=timezone.now,
        verbose_name="Last Bill Date",
        help_text="Last date up to which bill was generated"
    )

    # ---- Status ----
    status = models.BooleanField(
        default=False,
        verbose_name="Active Customer",
        help_text="If True, customer is active"
    )
    is_auto_delivery = models.BooleanField(
        default=True,
        verbose_name="Auto Daily Delivery",
        help_text="If True, cron automatically adds regular quantity daily"
    )

    # ---- OTP Verification ----
    otp = models.CharField(max_length=6, blank=True, null=True)
    is_verified = models.BooleanField(
        default=False,
        verbose_name="Mobile Verified"
    )

    class Meta:
        verbose_name = "Customer"
        verbose_name_plural = "Customers"
        ordering = ['-date_joined']

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.email})"

    @property
    def total_due(self):
        """
        Calculate total pending due across all active delivery records.
        Mirrors Odoo's calculate_total_due method.
        """
        from billing.models import DeliveryRecord
        records = DeliveryRecord.objects.filter(customer=self, is_approved=True)
        return sum(r.due for r in records)

    @property
    def full_name(self):
        return self.get_full_name() or self.username
