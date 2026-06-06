"""
Management Command: create_daily_records
========================================
Run this every day via cron job to create delivery records for all active customers.
Mirrors Odoo's management_action_cron scheduled action.

Usage:
    python manage.py create_daily_records

Cron (Linux) — run at 6:00 AM every day:
    0 6 * * * cd /path/to/project && python manage.py create_daily_records
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from billing.models import DeliveryRecord
from accounts.models import Customer
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Create daily delivery records for all active customers'

    def handle(self, *args, **kwargs):
        """
        For every active customer (status=True), create a DeliveryRecord for today.
        This mirrors the Odoo cron: management_action_cron()
        """
        today = timezone.now().date()
        active_customers = Customer.objects.filter(status=True)
        created_count = 0
        skipped_count = 0

        self.stdout.write(f"Processing {active_customers.count()} active customers...")

        for customer in active_customers:
            # Skip if already created today (prevent duplicates)
            already_exists = DeliveryRecord.objects.filter(
                customer=customer,
                created_at__date=today,
                is_regular=True
            ).exists()

            if already_exists:
                skipped_count += 1
                self.stdout.write(f"  SKIP: {customer.full_name} (already created today)")
                continue

            # Create the record — model's save() handles amount & wallet deduction
            try:
                record = DeliveryRecord(
                    customer=customer,
                    qty=customer.regular_qty,
                    message='I have taken this quantity',
                    is_regular=True,    # Regular daily delivery
                    is_approved=True
                )
                record.save()
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  CREATED: {customer.full_name} | {customer.regular_qty}L | ₹{record.amount}"
                    )
                )
            except Exception as e:
                logger.error(f"Error creating record for {customer.full_name}: {e}")
                self.stdout.write(self.style.ERROR(f"  ERROR: {customer.full_name} — {e}"))

        self.stdout.write(
            self.style.SUCCESS(
                f"\nDone! Created: {created_count}, Skipped: {skipped_count}"
            )
        )
