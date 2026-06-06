import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "send_bill_management_system.settings")
django.setup()

from django.test import Client
from accounts.models import Customer
from django.urls import reverse

# Create a test admin user if none exists
admin_user, created = Customer.objects.get_or_create(
    username="testadmin",
    email="admin@test.com",
    is_staff=True,
    is_superuser=True
)
if created:
    admin_user.set_password("admin123")
    admin_user.save()

client = Client()

print("--- Testing Public Endpoints ---")
urls = ['/', '/login/', '/signup/']
for url in urls:
    response = client.get(url)
    print(f"GET {url} -> {response.status_code}")

print("\n--- Testing Authenticated Endpoints (Logged In) ---")
client.force_login(admin_user)

auth_urls = [
    '/dashboard/',
    '/transactions/',
    '/bill-check/',
    '/payments/',
    '/request-extra/',
    '/cancel-delivery/',
    '/staff/updates/',
    '/staff/dues/',
    '/staff/customers/',
    f'/staff/customers/{admin_user.id}/',
    '/profile/',
]

for url in auth_urls:
    response = client.get(url)
    print(f"GET {url} -> {response.status_code}")

print("\n--- Testing API Endpoints ---")
api_urls = [
    '/api/homepage/',
    '/api/customers/',
    '/api/user-profile/',
    '/api/history/'
]
for url in api_urls:
    response = client.get(url)
    print(f"GET {url} -> {response.status_code}")

