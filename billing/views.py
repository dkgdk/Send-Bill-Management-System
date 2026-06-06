"""
Billing Views
=============
All views for the billing & delivery management system.

Views:
- dashboard          : Main dashboard (admin or customer)
- transaction_view   : Monthly delivery history
- bill_check_view    : Current bill status
- payment_history    : All monthly bills
- request_extra_qty  : Customer requests extra milk today
- cancel_delivery    : Customer cancels today's delivery
- customer_updates   : Admin sees today's extra/cancel requests
- customer_dues      : Admin sees all customers with dues
- generate_bill      : Admin generates monthly bill
"""

import logging
from datetime import datetime, timedelta
from calendar import monthrange
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum
from .models import DeliveryRecord, BillPayment
from accounts.models import Customer

logger = logging.getLogger(__name__)


# -----------------------------------------------------------------------
# HELPER: Send SMS
# -----------------------------------------------------------------------

def _send_sms(to_number, message_body):
    from accounts.views import send_sms
    return send_sms(to_number, message_body)


# -----------------------------------------------------------------------
# DASHBOARD
# -----------------------------------------------------------------------

@login_required
def dashboard(request):
    """
    Main landing page after login.
    - Admin: sees all customers, dues, today's activity
    - Customer: sees their profile summary
    Mirrors Odoo's /adminPage and /profile routes.
    """
    user = request.user

    if user.is_staff:
        # Admin dashboard
        total_customers = Customer.objects.filter(status=True).count()
        today = timezone.now().date()
        today_records = DeliveryRecord.objects.filter(
            created_at__date=today, is_approved=True
        )
        today_total_qty = today_records.aggregate(Sum('qty'))['qty__sum'] or 0
        today_total_amount = today_records.aggregate(Sum('amount'))['amount__sum'] or 0

        # Customers with dues
        all_customers = Customer.objects.filter(status=True)
        customers_with_dues = []
        for c in all_customers:
            if c.total_due > 0:
                customers_with_dues.append(c)

        # Today's extra/cancel requests
        today_start = timezone.now().replace(hour=0, minute=0, second=1)
        today_end = timezone.now().replace(hour=23, minute=59, second=59)
        updates = DeliveryRecord.objects.filter(
            is_regular=False,
            created_at__gte=today_start,
            created_at__lte=today_end
        )

        context = {
            'total_customers': total_customers,
            'today_records': today_records,
            'today_total_qty': today_total_qty,
            'today_total_amount': today_total_amount,
            'customers_with_dues': customers_with_dues,
            'updates': updates,
            'is_admin': True,
        }
    else:
        # Customer dashboard
        # Get last 10 delivery records
        recent_records = DeliveryRecord.objects.filter(
            customer=user, is_approved=True
        )[:10]

        # Get latest bill
        latest_bill = BillPayment.objects.filter(customer=user).first()

        context = {
            'user': user,
            'recent_records': recent_records,
            'latest_bill': latest_bill,
            'is_admin': False,
        }

    return render(request, 'billing/dashboard.html', context)


# -----------------------------------------------------------------------
# TRANSACTION HISTORY (Customer sees monthly delivery log)
# -----------------------------------------------------------------------

@login_required
def transaction_view(request):
    """
    Shows monthly delivery records for the logged-in customer.
    Mirrors Odoo's /transaction route with month filter.
    """
    user = request.user

    # Default to current month
    now = timezone.now()
    year = int(request.GET.get('year', now.year))
    month = int(request.GET.get('month', now.month))

    # Month start and end
    month_days = monthrange(year, month)[1]
    month_start = timezone.make_aware(datetime(year, month, 1, 0, 0, 1))
    month_end = timezone.make_aware(datetime(year, month, month_days, 23, 59, 59))

    records = DeliveryRecord.objects.filter(
        customer=user,
        created_at__gte=month_start,
        created_at__lte=month_end,
        is_approved=True
    )

    total_bill = sum(r.amount for r in records)
    total_paid = sum(r.paid for r in records)
    total_due = sum(r.due for r in records)

    # Months for navigation dropdown
    months = [(i, datetime(2000, i, 1).strftime('%B')) for i in range(1, 13)]

    context = {
        'records': records,
        'total_bill': total_bill,
        'total_paid': total_paid,
        'total_due': total_due,
        'selected_year': year,
        'selected_month': month,
        'months': months,
        'years': list(range(now.year - 3, now.year + 1)),
    }
    return render(request, 'billing/transactions.html', context)


# -----------------------------------------------------------------------
# BILL CHECK (Current period bill for customer)
# -----------------------------------------------------------------------

@login_required
def bill_check_view(request):
    """
    Shows the current outstanding bill from compute_date till now.
    Mirrors Odoo's /customer/Bill/Check route.
    """
    user = request.user
    now = timezone.now()
    start_date = user.compute_date  # Last bill generation date

    records = DeliveryRecord.objects.filter(
        customer=user,
        created_at__gt=start_date,
        created_at__lte=now,
        is_approved=True
    )

    total_qty = sum(r.qty for r in records)
    total_amount = sum(r.amount for r in records)
    total_paid = sum(r.paid for r in records)
    total_due = sum(r.due for r in records)
    days = records.count()

    if total_amount == 0:
        status = 'No Records'
    elif total_amount == total_paid:
        status = 'Fully Paid'
    elif total_paid > 0:
        status = 'Partially Paid'
    else:
        status = 'Unpaid'

    context = {
        'total_qty': total_qty,
        'total_amount': total_amount,
        'total_paid': total_paid,
        'total_due': total_due,
        'days': days,
        'status': status,
        'from_date': start_date,
        'to_date': now,
    }
    return render(request, 'billing/bill_check.html', context)


# -----------------------------------------------------------------------
# PAYMENT HISTORY (Monthly bills list)
# -----------------------------------------------------------------------

@login_required
def payment_history_view(request):
    """
    Shows all monthly bills for the customer.
    Mirrors Odoo's /payment route.
    """
    user = request.user
    bills = BillPayment.objects.filter(customer=user).exclude(description='test')[:12]

    context = {
        'bills': bills,
    }
    return render(request, 'billing/payment_history.html', context)


# -----------------------------------------------------------------------
# REQUEST EXTRA QTY (Customer requests more milk today)
# -----------------------------------------------------------------------

@login_required
def request_extra_qty_view(request):
    """
    Customer can request extra quantity beyond their daily default.
    Mirrors Odoo's /customer/submit route.
    """
    user = request.user

    if not user.status:
        messages.error(request, "Your account is not active. Contact admin.")
        return redirect('dashboard')

    if request.method == 'POST':
        qty = request.POST.get('qty', '')
        description = request.POST.get('description') or "updated this quantity"

        try:
            from decimal import Decimal
            qty = Decimal(str(qty))
        except:
            messages.error(request, "Invalid quantity.")
            return redirect('request_extra')

        # Create delivery record (NOT regular, so is_regular=False)
        record = DeliveryRecord(
            customer=user,
            qty=qty,
            message=description,
            is_regular=False  # Extra/special request
        )
        record.save()  # save() auto-calculates amount & deducts wallet

        # Notify admin via SMS
        from django.conf import settings
        msg = (
            f'"{user.full_name}" wants "{qty}" litre extra.\n'
            f'Mobile: {user.mobile}\n'
            f'Daily: {user.regular_qty}'
        )
        _send_sms(settings.ADMIN_MOBILE_NO, msg)

        messages.success(request, f"Extra request for {qty}L submitted!")
        return redirect('dashboard')

    # GET — show today's requests
    today = timezone.now().date()
    today_requests = DeliveryRecord.objects.filter(
        customer=user, created_at__date=today, is_regular=False
    )
    context = {'today_requests': today_requests, 'user': user}
    return render(request, 'billing/request_extra.html', context)


# -----------------------------------------------------------------------
# CANCEL TODAY'S DELIVERY
# -----------------------------------------------------------------------

@login_required
def cancel_delivery_view(request):
    """
    Cancel today's regular delivery record.
    Mirrors Odoo's /customer/cancel/submit route.
    """
    user = request.user
    today = timezone.now().date()
    yesterday = timezone.now() - timedelta(days=1)
    tomorrow = timezone.now() + timedelta(days=1)

    # Find today's regular delivery record (is_regular=True, is_approved=True)
    record = DeliveryRecord.objects.filter(
        customer=user,
        qty=user.regular_qty,
        message='I have taken this quantity',
        is_regular=True,
        is_approved=True,
        created_at__gt=yesterday,
        created_at__lt=tomorrow
    ).first()

    if request.method == 'POST':
        if record:
            if record.is_approved:
                record.cancel()  # Refunds wallet, marks as cancelled

                # Notify admin via SMS
                from django.conf import settings
                msg = (
                    f'{user.full_name} declined today\'s quantity.\n'
                    f'Daily: {user.regular_qty}L\n'
                    f'Mobile: {user.mobile}'
                )
                _send_sms(settings.ADMIN_MOBILE_NO, msg)

                messages.success(request, "Today's delivery cancelled successfully.")
            else:
                messages.info(request, "Delivery already cancelled.")
        else:
            messages.warning(request, "No delivery record found for today.")
        return redirect('dashboard')

    context = {'record': record}
    return render(request, 'billing/cancel_delivery.html', context)


# -----------------------------------------------------------------------
# CUSTOMER UPDATES (Admin view — today's extra/cancel requests)
# -----------------------------------------------------------------------

@login_required
def customer_updates_view(request):
    """
    Admin sees all extra quantity requests and cancellations for today.
    Mirrors Odoo's /customerUpdates route.
    Only accessible by staff (admin).
    """
    if not request.user.is_staff:
        messages.error(request, "Admin access required.")
        return redirect('dashboard')

    today_start = timezone.now().replace(hour=0, minute=0, second=1)
    today_end = timezone.now().replace(hour=23, minute=59, second=59)

    updates = DeliveryRecord.objects.filter(
        is_regular=False,
        created_at__gte=today_start,
        created_at__lte=today_end
    ).select_related('customer')

    context = {'updates': updates}
    return render(request, 'billing/customer_updates.html', context)


# -----------------------------------------------------------------------
# CUSTOMER DUES (Admin view — all customers with pending dues)
# -----------------------------------------------------------------------

@login_required
def customer_dues_view(request):
    """
    Admin sees all active customers and their total dues.
    Mirrors Odoo's /customerDues route.
    """
    if not request.user.is_staff:
        messages.error(request, "Admin access required.")
        return redirect('dashboard')

    all_customers = Customer.objects.filter(status=True)
    context = {'customers': all_customers}
    return render(request, 'billing/customer_dues.html', context)


# -----------------------------------------------------------------------
# GENERATE MONTHLY BILL (Admin action)
# -----------------------------------------------------------------------

@login_required
def generate_bill_view(request, customer_id):
    """
    Admin generates a monthly bill for a specific customer.
    Mirrors Odoo's payment_action_cron logic.
    """
    if not request.user.is_staff:
        messages.error(request, "Admin access required.")
        return redirect('dashboard')

    customer = get_object_or_404(Customer, pk=customer_id)

    # Create a new bill from compute_date to now
    bill = BillPayment.objects.create(
        customer=customer,
        from_date=customer.compute_date,
        to_date=timezone.now(),
        description=f"Monthly Bill - {timezone.now().strftime('%B %Y')}"
    )
    bill.recalculate()  # Calculate totals

    # Update customer's compute_date to now
    customer.compute_date = timezone.now()
    customer.save(update_fields=['compute_date'])

    # Send SMS to customer if verified
    if customer.is_verified and customer.mobile:
        msg = (
            f'Hi {customer.full_name},\n'
            f'Your bill for this period:\n'
            f'Total: ₹{bill.total_bill}\n'
            f'Paid: ₹{bill.paid}\n'
            f'Due: ₹{bill.due}\n'
            f'Days: {bill.no_of_days}'
        )
        _send_sms(customer.mobile, msg)

    messages.success(request, f"Bill generated for {customer.full_name}. Due: ₹{bill.due}")
    return redirect('customer_dues')


# -----------------------------------------------------------------------
# ALL CUSTOMERS LIST (Admin)
# -----------------------------------------------------------------------

@login_required
def customer_list_view(request):
    """Admin sees all customers."""
    if not request.user.is_staff:
        return redirect('dashboard')

    customers = Customer.objects.filter(is_staff=False).order_by('-date_joined')
    context = {'customers': customers}
    return render(request, 'billing/customer_list.html', context)


# -----------------------------------------------------------------------
# CUSTOMER DETAIL (Admin)
# -----------------------------------------------------------------------

@login_required
def customer_detail_view(request, customer_id):
    """Admin sees a customer's full details and history."""
    if not request.user.is_staff:
        return redirect('dashboard')

    customer = get_object_or_404(Customer, pk=customer_id)
    records = DeliveryRecord.objects.filter(customer=customer)[:30]
    bills = BillPayment.objects.filter(customer=customer)[:12]

    context = {
        'customer': customer,
        'records': records,
        'bills': bills,
    }
    return render(request, 'billing/customer_detail.html', context)


# -----------------------------------------------------------------------
# TOGGLE CUSTOMER STATUS (Admin)
# -----------------------------------------------------------------------

@login_required
def toggle_customer_status(request, customer_id):
    """Admin can activate or deactivate a customer."""
    if not request.user.is_staff:
        return redirect('dashboard')

    customer = get_object_or_404(Customer, pk=customer_id)
    customer.status = not customer.status
    customer.save(update_fields=['status'])
    
    state = "activated" if customer.status else "deactivated"
    messages.success(request, f"Customer {customer.full_name} has been {state}.")
    
    # Redirect back to where they came from
    return redirect(request.META.get('HTTP_REFERER', 'customer_list'))


# -----------------------------------------------------------------------
# ADD FUNDS TO WALLET (Admin)
# -----------------------------------------------------------------------

@login_required
def add_funds_view(request, customer_id):
    """Admin can manually add funds to a customer's wallet."""
    if not request.user.is_staff:
        return redirect('dashboard')

    if request.method == 'POST':
        customer = get_object_or_404(Customer, pk=customer_id)
        amount = request.POST.get('amount', 0)
        try:
            from decimal import Decimal
            amount = Decimal(amount)
            if amount > 0:
                customer.wallet += amount
                customer.save(update_fields=['wallet'])
                
                # Automatically process payments for any unpaid bills
                unpaid_bills = BillPayment.objects.filter(customer=customer, status__in=['unpaid', 'partially'])
                for bill in unpaid_bills:
                    if customer.wallet > 0:
                        bill.process_payment()
                
                messages.success(request, f"Successfully added ₹{amount} to {customer.full_name}'s wallet.")
            else:
                messages.error(request, "Please enter a valid positive amount.")
        except:
            messages.error(request, "Invalid amount entered.")
            
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('customer_detail', customer_id=customer_id)


# -----------------------------------------------------------------------
# ALL GENERATED BILLS (Admin)
# -----------------------------------------------------------------------

@login_required
def all_bills_view(request):
    """Admin sees all bills generated for all customers."""
    if not request.user.is_staff:
        return redirect('dashboard')

    bills = BillPayment.objects.all().select_related('customer').order_by('-created_at')
    context = {'bills': bills}
    return render(request, 'billing/all_bills.html', context)
