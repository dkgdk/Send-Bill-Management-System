"""
Main URL Configuration
======================
All app URLs are included here with clear comments.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django Admin
    path('admin/', admin.site.urls),

    # Accounts (login, signup, logout, profile)
    path('', include('accounts.urls')),

    # Billing (dashboard, transactions, bills, cancel, request)
    path('', include('billing.urls')),

    # Homepage (slider & products management)
    path('homepage/', include('homepage.urls')),

    # REST API (for mobile app)
    path('api/', include('api.urls')),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
