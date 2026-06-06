"""
Accounts Views
==============
Handles login, logout, signup, profile, and OTP verification.
All logic is clearly commented so you can follow along.
"""

import random
import math
import logging
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from .models import Customer
from .forms import CustomerSignupForm, CustomerLoginForm, CustomerProfileUpdateForm

logger = logging.getLogger(__name__)


# -----------------------------------------------------------------------
# HELPER: Send SMS (Twilio) — same as Odoo's _sendMessage()
# -----------------------------------------------------------------------

def send_sms(to_number, message_body):
    """
    Send SMS using Twilio. Returns True on success, False on failure.
    To enable: set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER in settings.py
    """
    try:
        from twilio.rest import Client
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        msg = client.messages.create(
            from_=settings.TWILIO_FROM_NUMBER,
            body=message_body,
            to='+91' + str(to_number)
        )
        logger.info(f"SMS sent: {msg.sid}")
        return True
    except Exception as e:
        logger.warning(f"SMS not sent: {e}")
        return False


# -----------------------------------------------------------------------
# LOGIN VIEW
# -----------------------------------------------------------------------

def login_view(request):
    """
    Handles GET (show form) and POST (process login).
    Mirrors Odoo's login page.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = CustomerLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.full_name}!")
            # Redirect admin to admin dashboard, customer to their dashboard
            next_url = request.GET.get('next', 'dashboard')
            return redirect(next_url)
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = CustomerLoginForm(request)

    return render(request, 'accounts/login.html', {'form': form})


# -----------------------------------------------------------------------
# LOGOUT VIEW
# -----------------------------------------------------------------------

def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


# -----------------------------------------------------------------------
# SIGNUP VIEW (Admin creates customer OR customer self-registers)
# -----------------------------------------------------------------------

def signup_view(request):
    """
    Customer registration. Mirrors Odoo's web signup page.
    """
    # If a regular logged-in customer tries to access this, redirect them.
    # But allow admins to use this page to add new customers.
    if request.user.is_authenticated and not request.user.is_staff:
        return redirect('dashboard')

    if request.method == 'POST':
        form = CustomerSignupForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.compute_date = user.start_date  # Initialize compute_date = start_date
            user.save()
            
            if request.user.is_authenticated and request.user.is_staff:
                messages.success(request, f"Customer {user.full_name} created successfully!")
                return redirect('customer_list')
            else:
                messages.success(request, "Account created! Please login.")
                return redirect('login')
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = CustomerSignupForm()

    return render(request, 'accounts/signup.html', {'form': form})


# -----------------------------------------------------------------------
# PROFILE VIEW
# -----------------------------------------------------------------------

@login_required
def profile_view(request):
    """
    View and update customer profile.
    Mirrors Odoo's /profile and /customer/form routes.
    """
    if request.method == 'POST':
        form = CustomerProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('profile')
        else:
            messages.error(request, "Please fix the errors.")
    else:
        form = CustomerProfileUpdateForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form, 'user': request.user})


# -----------------------------------------------------------------------
# OTP VERIFICATION — Send OTP
# -----------------------------------------------------------------------

@login_required
def send_otp_view(request):
    """
    Generate a 6-digit OTP and send it to the customer's mobile.
    Mirrors Odoo's /customerOtp route.
    """
    user = request.user

    # Generate 6-digit OTP
    otp = ''.join([str(math.floor(random.random() * 10)) for _ in range(6)])
    user.otp = otp
    user.save(update_fields=['otp'])

    admin_mobile = getattr(settings, 'ADMIN_MOBILE_NO', '')
    message = (
        f"Hi {user.full_name},\n"
        f"Your mobile verification OTP is: {otp}\n"
        f"Use this OTP to verify your mobile number.\n"
        f"For help contact: {admin_mobile}"
    )

    success = send_sms(user.mobile, message)
    if success:
        messages.success(request, f"OTP sent to {user.mobile}")
    else:
        messages.warning(request, f"OTP: {otp} (SMS service not configured — shown for dev)")

    return render(request, 'accounts/otp.html', {'mobile': user.mobile})


# -----------------------------------------------------------------------
# OTP VERIFICATION — Verify OTP
# -----------------------------------------------------------------------

@login_required
def verify_otp_view(request):
    """
    Verify the OTP entered by the customer.
    Mirrors Odoo's /OtpVerify route.
    """
    if request.method == 'POST':
        entered_otp = request.POST.get('otp', '')
        user = request.user
        if user.otp and user.otp == entered_otp:
            user.is_verified = True
            user.otp = None  # Clear OTP after verification
            user.save(update_fields=['is_verified', 'otp'])
            messages.success(request, "Mobile number verified successfully!")
            return redirect('profile')
        else:
            messages.error(request, "Invalid OTP. Please try again.")
            return render(request, 'accounts/otp.html', {'mobile': user.mobile, 'error': True})

    return redirect('send_otp')
