"""
Accounts Admin
==============
Register Customer model in Django admin with a nice interface.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Customer


@admin.register(Customer)
class CustomerAdmin(UserAdmin):
    """
    Extends Django's built-in UserAdmin to include our custom fields.
    """
    list_display = ['username', 'full_name', 'email', 'mobile', 'status',
                    'wallet', 'rate', 'regular_qty', 'pay_based', 'is_verified']
    list_filter = ['status', 'pay_based', 'is_verified', 'is_staff']
    search_fields = ['username', 'email', 'mobile', 'first_name', 'last_name']
    ordering = ['-date_joined']

    # Add our custom fields to the admin form
    fieldsets = UserAdmin.fieldsets + (
        ('Customer Profile', {
            'fields': (
                'mobile', 'address', 'profile_image',
                'rate', 'regular_qty', 'pay_based',
                'wallet', 'start_date', 'compute_date',
                'status', 'otp', 'is_verified',
            )
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Customer Profile', {
            'fields': (
                'mobile', 'address',
                'rate', 'regular_qty', 'pay_based',
                'wallet', 'start_date', 'status',
            )
        }),
    )
