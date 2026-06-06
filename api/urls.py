"""
API URL Patterns
================
"""

from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('login/',          views.login_api,         name='api_login'),
    path('signup/',         views.signup_api,         name='api_signup'),

    # Profile
    path('user-profile/',   views.user_profile_api,  name='api_user_profile'),
    path('update-profile/', views.update_profile_api, name='api_update_profile'),

    # Delivery actions
    path('user-request/',   views.user_request_api,  name='api_user_request'),
    path('cancel/',         views.cancel_api,         name='api_cancel'),
    path('history/',        views.history_api,        name='api_history'),

    # Homepage content
    path('homepage/',       views.homepage_api,       name='api_homepage'),

    # Admin
    path('customers/',      views.customer_list_api,  name='api_customers'),
]
