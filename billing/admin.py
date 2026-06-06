"""
Billing Admin
=============
"""

from django.contrib import admin
from .models import DeliveryRecord, BillPayment


@admin.register(DeliveryRecord)
class DeliveryRecordAdmin(admin.ModelAdmin):
    list_display = ['customer', 'qty', 'amount', 'paid', 'get_due',
                    'get_status', 'is_approved', 'is_regular', 'created_at']
    list_filter = ['is_approved', 'is_regular', 'pay_based', 'created_at']
    search_fields = ['customer__username', 'customer__email', 'customer__first_name']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    readonly_fields = ['amount', 'paid', 'created_at']

    def get_due(self, obj):
        return obj.due
    get_due.short_description = 'Due (₹)'

    def get_status(self, obj):
        return obj.status_display
    get_status.short_description = 'Status'


@admin.register(BillPayment)
class BillPaymentAdmin(admin.ModelAdmin):
    list_display = ['customer', 'from_date', 'to_date', 'no_of_days',
                    'total_qty', 'total_bill', 'paid', 'get_due', 'status']
    list_filter = ['status', 'created_at']
    search_fields = ['customer__username', 'customer__email']
    date_hierarchy = 'created_at'
    actions = ['recalculate_bills']

    def get_due(self, obj):
        return obj.due
    get_due.short_description = 'Due (₹)'

    def recalculate_bills(self, request, queryset):
        for bill in queryset:
            bill.recalculate()
        self.message_user(request, f"Recalculated {queryset.count()} bills.")
    recalculate_bills.short_description = "Recalculate selected bills"
