"""
Accounts URLs
=============
"""

from django.urls import path
from . import views

urlpatterns = [
    path('',          views.login_view,    name='home'),
    path('login/',    views.login_view,    name='login'),
    path('logout/',   views.logout_view,   name='logout'),
    path('signup/',   views.signup_view,   name='signup'),
    path('profile/',  views.profile_view,  name='profile'),

    # OTP verification
    path('otp/send/',   views.send_otp_view,   name='send_otp'),
    path('otp/verify/', views.verify_otp_view,  name='verify_otp'),
]
