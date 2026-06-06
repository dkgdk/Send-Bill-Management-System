"""
Billing URLs
============
"""

from django.urls import path
from . import views

urlpatterns = [
    # Dashboard (main page after login)
    path('dashboard/',         views.dashboard,              name='dashboard'),

    # Customer: transaction history by month
    path('transactions/',      views.transaction_view,       name='transactions'),

    # Customer: current bill status
    path('bill-check/',        views.bill_check_view,        name='bill_check'),

    # Customer: all monthly bills
    path('payments/',          views.payment_history_view,   name='payment_history'),

    # Customer: request extra quantity today
    path('request-extra/',     views.request_extra_qty_view, name='request_extra'),

    # Customer: cancel today's delivery
    path('cancel-delivery/',   views.cancel_delivery_view,   name='cancel_delivery'),

    # Admin: today's extra/cancel updates
    path('staff/updates/',     views.customer_updates_view,  name='customer_updates'),

    # Admin: all customers with dues
    path('staff/dues/',        views.customer_dues_view,     name='customer_dues'),

    # Admin: generate monthly bill for customer
    path('staff/generate-bill/<int:customer_id>/',
         views.generate_bill_view, name='generate_bill'),

    # Admin: customer list
    path('staff/customers/',   views.customer_list_view,     name='customer_list'),

    # Admin: customer detail
    path('staff/customers/<int:customer_id>/',
         views.customer_detail_view, name='customer_detail'),
         
    # Admin: toggle customer active status
    path('staff/customers/<int:customer_id>/toggle-status/',
         views.toggle_customer_status, name='toggle_customer_status'),
         
    # Admin: add funds to customer wallet
    path('staff/customers/<int:customer_id>/add-funds/',
         views.add_funds_view, name='add_funds'),
         
    # Admin: all generated bills globally
    path('staff/all-bills/',   views.all_bills_view,         name='all_bills'),
]
