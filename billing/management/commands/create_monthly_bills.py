"""
Management Command: create_monthly_bills
=========================================
Run this every month to auto-generate bills for all active customers and send SMS.
Mirrors Odoo's payment_action_cron scheduled action.

Usage:
    python manage.py create_monthly_bills

Cron (Linux) — run at 8:00 AM on 1st of every month:
    0 8 1 * * cd /path/to/project && python manage.py create_monthly_bills
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from billing.models import BillPayment
from accounts.models import Customer
from accounts.views import send_sms
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Create monthly bills for all active customers and send SMS notifications'

    def handle(self, *args, **kwargs):
        """
        For every active customer, create a BillPayment record from their
        compute_date to now, and send SMS if mobile is verified.
        Mirrors Odoo's payment_action_cron().
        """
        active_customers = Customer.objects.filter(status=True)
        created_count = 0

        self.stdout.write(f"Generating bills for {active_customers.count()} customers...")

        for customer in active_customers:
            try:
                # Create bill from last compute_date to now
                bill = BillPayment.objects.create(
                    customer=customer,
                    from_date=customer.compute_date,
                    to_date=timezone.now(),
                    description=f"Monthly Bill - {timezone.now().strftime('%B %Y')}"
                )
                bill.recalculate()  # Calculate all totals

                # Update compute_date to now (next bill starts from here)
                customer.compute_date = timezone.now()
                customer.save(update_fields=['compute_date'])

                self.stdout.write(
                    self.style.SUCCESS(
                        f"  BILL: {customer.full_name} | Total: ₹{bill.total_bill} | Due: ₹{bill.due}"
                    )
                )
                created_count += 1

                # Send SMS to customer if mobile is verified
                if customer.is_verified and customer.mobile:
                    msg = (
                        f'Hi {customer.full_name},\n'
                        f'Monthly bill generated:\n'
                        f'Days: {bill.no_of_days}\n'
                        f'Total: ₹{bill.total_bill}\n'
                        f'Paid: ₹{bill.paid}\n'
                        f'Due: ₹{bill.due}'
                    )
                    sms_sent = send_sms(customer.mobile, msg)
                    if sms_sent:
                        self.stdout.write(f"    SMS sent to {customer.mobile}")
                    else:
                        self.stdout.write(f"    SMS failed for {customer.mobile}")

            except Exception as e:
                logger.error(f"Error creating bill for {customer.full_name}: {e}")
                self.stdout.write(self.style.ERROR(f"  ERROR: {customer.full_name} — {e}"))

        self.stdout.write(
            self.style.SUCCESS(f"\nDone! Bills created: {created_count}")
        )
