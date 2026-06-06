"""
Billing Models
==============
Two main models:

1. DeliveryRecord  → Mirrors Odoo's 'management' model
   - Created daily for each active customer (via cron/management command)
   - Tracks quantity, amount, paid, due for each day
   - Customer can cancel today's delivery
   - Customer can request extra quantity

2. BillPayment → Mirrors Odoo's 'bill.payment' model
   - Monthly bill summary for a customer
   - Aggregates all DeliveryRecords in a date range
   - Tracks total qty, total bill, paid, due
   - Status: fully paid / partially paid / unpaid
"""

from django.db import models
from django.utils import timezone
from django.conf import settings
from decimal import Decimal


class DeliveryRecord(models.Model):
    """
    One record per customer per day.
    Created automatically by the daily cron job (management command).
    Also created when customer requests extra quantity.

    Status logic (mirrors Odoo's cal_daily):
    - paid   : due == 0
    - due    : 0 < due < amount (partially paid)
    - unpaid : due == amount (nothing paid)
    """

    STATUS_CHOICES = [
        ('paid', 'Paid'),
        ('due', 'Partially Paid'),
        ('unpaid', 'Unpaid'),
    ]

    # Link to customer
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='delivery_records',
        verbose_name="Customer"
    )

    # Quantity of milk
    qty = models.DecimalField(
        max_digits=6, decimal_places=2, default=0,
        verbose_name="Quantity (Litres)"
    )

    # Message / note from customer
    message = models.TextField(
        default='I have taken this quantity',
        verbose_name="Note"
    )

    # Payment basis for this record
    PAY_BASED_CHOICES = [
        ('daily', 'Daily'),
        ('monthly', 'Monthly'),
    ]
    pay_based = models.CharField(
        max_length=10, choices=PAY_BASED_CHOICES, default='daily'
    )

    # Financials
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name="Total Amount (₹)"
    )
    paid = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name="Paid (₹)"
    )

    # is_approved: False = cancelled/not taken
    is_approved = models.BooleanField(
        default=True,
        verbose_name="Approved / Taken",
        help_text="Uncheck to cancel today's delivery"
    )

    # is_regular: True = auto-created by cron; False = customer-requested
    is_regular = models.BooleanField(
        default=True,
        verbose_name="Regular Delivery",
        help_text="False means customer requested extra quantity"
    )

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Delivery Record"
        verbose_name_plural = "Delivery Records"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.customer.full_name} | {self.created_at.date()} | {self.qty}L"

    # ------------------------------------------------------------------
    # COMPUTED PROPERTIES (like Odoo's @api.depends fields)
    # ------------------------------------------------------------------

    @property
    def due(self):
        """Amount still unpaid. Mirrors Odoo's cal_due."""
        return max(Decimal('0'), self.amount - self.paid)

    @property
    def status(self):
        """Payment status. Mirrors Odoo's cal_daily."""
        d = self.due
        if d <= 0:
            return 'paid'
        elif 0 < d < self.amount:
            return 'due'
        else:
            return 'unpaid'

    @property
    def status_display(self):
        return dict(self.STATUS_CHOICES).get(self.status, self.status)

    @property
    def status_badge_color(self):
        colors = {'paid': 'success', 'due': 'warning', 'unpaid': 'danger'}
        return colors.get(self.status, 'secondary')

    # ------------------------------------------------------------------
    # SAVE LOGIC (mirrors Odoo's create method)
    # ------------------------------------------------------------------

    def save(self, *args, **kwargs):
        """
        On first save (create), auto-fill qty, pay_based, amount
        and deduct from wallet if balance available.
        Mirrors Odoo's Management.create() logic.
        """
        is_new = self.pk is None   # True only when creating, not updating

        if is_new:
            customer = self.customer
            # Use customer's default qty if not set
            if not self.qty:
                self.qty = customer.regular_qty
            self.pay_based = customer.pay_based
            # Calculate amount = qty × rate
            self.amount = self.qty * customer.rate

            # Deduct from wallet (mirrors Odoo wallet logic)
            if customer.wallet >= self.amount:
                customer.wallet -= self.amount
                self.paid = self.amount
            elif customer.wallet > 0:
                self.paid = customer.wallet
                customer.wallet = Decimal('0')
            # Save wallet change
            customer.save(update_fields=['wallet'])

        super().save(*args, **kwargs)

    def cancel(self):
        """
        Cancel this delivery record and refund wallet.
        Mirrors Odoo's write({'check_in': False}) logic.
        """
        if self.is_approved:
            # Refund what was paid back to wallet
            self.customer.wallet += self.paid
            self.customer.save(update_fields=['wallet'])
            self.paid = Decimal('0')
            self.is_approved = False
            self.message = "I have cancel this quantity"
            self.is_regular = False
            self.save(update_fields=['paid', 'is_approved', 'message', 'is_regular'])


class BillPayment(models.Model):
    """
    Monthly bill summary for a customer.
    Mirrors Odoo's 'bill.payment' model.

    Aggregates all DeliveryRecords between from_date and to_date.
    Status updates automatically based on paid vs total.
    """

    STATUS_CHOICES = [
        ('fully', 'Fully Paid'),
        ('partially', 'Partially Paid'),
        ('unpaid', 'Unpaid'),
    ]

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bill_payments',
        verbose_name="Customer"
    )

    # Date range for this bill
    from_date = models.DateTimeField(verbose_name="From Date")
    to_date = models.DateTimeField(
        null=True, blank=True,
        verbose_name="To Date"
    )

    # Aggregated figures (computed in the view/signal)
    total_qty = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_bill = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    no_of_days = models.IntegerField(default=0)

    status = models.CharField(
        max_length=15, choices=STATUS_CHOICES, default='unpaid'
    )
    description = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Bill Payment"
        verbose_name_plural = "Bill Payments"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.customer.full_name} | Bill {self.created_at.strftime('%b %Y')}"

    @property
    def due(self):
        """Amount still unpaid."""
        return max(Decimal('0'), self.total_bill - self.paid)

    @property
    def status_badge_color(self):
        colors = {'fully': 'success', 'partially': 'warning', 'unpaid': 'danger'}
        return colors.get(self.status, 'secondary')

    def recalculate(self):
        """
        Recalculate totals from linked DeliveryRecords.
        Mirrors Odoo's cal_bill computed method.
        """
        if not self.to_date:
            self.to_date = timezone.now()

        records = DeliveryRecord.objects.filter(
            customer=self.customer,
            created_at__gte=self.from_date,
            created_at__lte=self.to_date,
            is_approved=True
        )
        self.no_of_days = records.count()
        self.total_qty = sum(r.qty for r in records)
        self.total_bill = sum(r.amount for r in records)
        self.paid = sum(r.paid for r in records)

        # Update status
        if self.due <= 0:
            self.status = 'fully'
        elif self.paid > 0:
            self.status = 'partially'
        else:
            self.status = 'unpaid'

        self.save()

    def process_payment(self):
        """
        Process wallet payment for all due records in this bill range.
        Mirrors Odoo's pay_btn method.
        """
        records = DeliveryRecord.objects.filter(
            customer=self.customer,
            created_at__gte=self.from_date,
            created_at__lte=self.to_date,
            is_approved=True
        )
        available = self.customer.wallet
        for record in records:
            if record.due > 0:
                if record.due <= available:
                    available -= record.due
                    record.paid += record.due
                elif available > 0:
                    record.paid += available
                    available = Decimal('0')
                record.save(update_fields=['paid'])

        self.customer.wallet = available
        self.customer.save(update_fields=['wallet'])
        self.recalculate()
