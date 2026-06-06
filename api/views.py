"""
REST API Views
==============
All API endpoints for the mobile app.
Mirrors all Odoo API routes from controllers/_main.py

Endpoints:
  POST /api/login/               → Login, returns token
  POST /api/signup/              → Register new customer
  POST /api/user-profile/        → Get profile data
  POST /api/update-profile/      → Update profile
  POST /api/user-request/        → Request extra quantity
  POST /api/cancel/              → Cancel today's delivery
  POST /api/history/             → Monthly delivery history
  GET  /api/homepage/            → Slider + products data
  GET  /api/customers/           → All customers list (admin)
"""

import logging
from datetime import datetime, timedelta
from calendar import monthrange
from django.utils import timezone
from django.conf import settings
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from accounts.models import Customer
from billing.models import DeliveryRecord, BillPayment
from homepage.models import HomeSlider, Product
from decimal import Decimal

logger = logging.getLogger(__name__)


# -----------------------------------------------------------------------
# HELPER: Build profile data dict (mirrors Odoo's getProfileData)
# -----------------------------------------------------------------------

def get_profile_data(user, request=None):
    """Return customer profile as a dictionary for JSON response."""
    image_url = ''
    if user.profile_image and request:
        image_url = request.build_absolute_uri(user.profile_image.url)

    return {
        'id': user.id,
        'name': user.full_name,
        'username': user.username,
        'email': user.email,
        'mobile': user.mobile or '',
        'address': user.address or '',
        'status': user.status,
        'wallet': float(user.wallet),
        'due': float(user.total_due),
        'qty': float(user.regular_qty),
        'rate': float(user.rate),
        'pay_based': user.pay_based,
        'start_date': user.start_date.strftime('%d/%m/%Y') if user.start_date else '',
        'is_verified': user.is_verified,
        'is_admin': user.is_staff,
        'image': image_url,
    }


# -----------------------------------------------------------------------
# LOGIN API — POST /api/login/
# -----------------------------------------------------------------------

@api_view(['POST'])
@permission_classes([AllowAny])
def login_api(request):
    """
    Login with email/username + password. Returns auth token.
    Mirrors Odoo's /login endpoint.
    """
    email = request.data.get('email', '')
    password = request.data.get('password', '')

    # Find user by email or username
    user = None
    try:
        user_obj = Customer.objects.get(email=email)
        user = authenticate(request, username=user_obj.username, password=password)
    except Customer.DoesNotExist:
        user = authenticate(request, username=email, password=password)

    if user:
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'success': True,
            'message': f'Welcome {user.full_name}!',
            'token': token.key,
            'data': get_profile_data(user, request)
        })
    else:
        return Response({'success': False, 'message': 'Invalid credentials.'}, status=401)


# -----------------------------------------------------------------------
# SIGNUP API — POST /api/signup/
# -----------------------------------------------------------------------

@api_view(['POST'])
@permission_classes([AllowAny])
def signup_api(request):
    """
    Register a new customer. Mirrors Odoo's /app/signup endpoint.
    """
    data = request.data
    try:
        if Customer.objects.filter(email=data.get('email', '')).exists():
            return Response({'success': False, 'message': 'Email already registered.'}, status=400)

        user = Customer.objects.create_user(
            username=data.get('username') or data.get('email'),
            email=data.get('email', ''),
            password=data.get('password', ''),
            first_name=data.get('name', '').split()[0] if data.get('name') else '',
            last_name=' '.join(data.get('name', '').split()[1:]) if data.get('name') else '',
            mobile=data.get('mobile', ''),
            address=data.get('address', ''),
            rate=Decimal(str(data.get('rate', 0))),
            regular_qty=Decimal(str(data.get('qty', 0))),
            pay_based=data.get('base', 'daily').lower(),
            start_date=data.get('start_date') or timezone.now(),
            compute_date=data.get('start_date') or timezone.now(),
        )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'success': True,
            'message': 'Account created successfully!',
            'token': token.key,
            'email': user.email,
        }, status=201)

    except Exception as e:
        logger.error(f"Signup error: {e}")
        return Response({'success': False, 'message': str(e)}, status=400)


# -----------------------------------------------------------------------
# USER PROFILE API — POST /api/user-profile/
# -----------------------------------------------------------------------

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_profile_api(request):
    """
    Get current user's profile. Mirrors Odoo's /app/user-profile.
    """
    return Response({
        'success': True,
        'message': 'User Profile Data.',
        'data': get_profile_data(request.user, request),
        'isAdmin': request.user.is_staff,
    })


# -----------------------------------------------------------------------
# UPDATE PROFILE API — POST /api/update-profile/
# -----------------------------------------------------------------------

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_profile_api(request):
    """
    Update user profile name/image. Mirrors Odoo's /app/update-profile.
    """
    user = request.user
    if request.data.get('name'):
        parts = request.data['name'].split()
        user.first_name = parts[0]
        user.last_name = ' '.join(parts[1:]) if len(parts) > 1 else ''
    if 'profile_image' in request.FILES:
        user.profile_image = request.FILES['profile_image']
    user.save()

    return Response({
        'success': True,
        'message': 'Profile updated.',
        'data': get_profile_data(user, request),
    })


# -----------------------------------------------------------------------
# USER REQUEST (Extra Qty) API — POST /api/user-request/
# -----------------------------------------------------------------------

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def user_request_api(request):
    """
    Submit extra quantity request. Mirrors Odoo's /app/user-request.
    """
    user = request.user
    if not user.status:
        return Response({'success': False, 'message': 'Account not active.'}, status=403)

    qty = request.data.get('regular_qty') or request.data.get('qty')
    description = request.data.get('description', 'updated this quantity')

    try:
        record = DeliveryRecord(
            customer=user,
            qty=Decimal(str(qty)),
            message=description,
            is_regular=False
        )
        record.save()
        return Response({'success': True, 'message': 'Extra request submitted!'})
    except Exception as e:
        return Response({'success': False, 'message': str(e)}, status=400)


# -----------------------------------------------------------------------
# CANCEL DELIVERY API — POST /api/cancel/
# -----------------------------------------------------------------------

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_api(request):
    """
    Cancel today's regular delivery. Mirrors Odoo's /app/cancel/submit.
    """
    user = request.user
    yesterday = timezone.now() - timedelta(days=1)
    tomorrow = timezone.now() + timedelta(days=1)

    record = DeliveryRecord.objects.filter(
        customer=user,
        qty=user.regular_qty,
        message='I have taken this quantity',
        is_regular=True,
        is_approved=True,
        created_at__gt=yesterday,
        created_at__lt=tomorrow
    ).first()

    if record:
        record.cancel()
        return Response({'success': True, 'message': 'Delivery cancelled.'})
    else:
        return Response({'success': False, 'message': 'No delivery record to cancel.'}, status=404)


# -----------------------------------------------------------------------
# DELIVERY HISTORY API — POST /api/history/
# -----------------------------------------------------------------------

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def history_api(request):
    """
    Returns monthly delivery history. Mirrors Odoo's /app/history.
    Optional: pass from_date as YYYY-MM to filter by month.
    """
    user = request.user
    now = timezone.now()

    from_date_str = request.data.get('from_date') or request.query_params.get('from_date', '')

    if from_date_str:
        year = int(from_date_str[:4])
        month = int(from_date_str[5:7])
    else:
        year = now.year
        month = now.month

    month_days = monthrange(year, month)[1]
    month_start = timezone.make_aware(datetime(year, month, 1, 0, 0, 0))
    month_end = timezone.make_aware(datetime(year, month, month_days, 23, 59, 59))

    records = DeliveryRecord.objects.filter(
        customer=user,
        created_at__gte=month_start,
        created_at__lte=month_end,
        is_approved=True
    )

    data = [{
        'date': r.created_at.strftime('%Y-%m-%d'),
        'qty': float(r.qty),
        'amount': float(r.amount),
        'paid': float(r.paid),
        'due': float(r.due),
        'status': r.status,
    } for r in records]

    return Response(data)


# -----------------------------------------------------------------------
# HOMEPAGE API — GET /api/homepage/
# -----------------------------------------------------------------------

@api_view(['GET'])
@permission_classes([AllowAny])
def homepage_api(request):
    """
    Returns slider images and products. Mirrors Odoo's /app/homepage.
    """
    sliders = [{
        'name': s.name,
        'image': request.build_absolute_uri(s.image.url) if s.image else '',
        'description': s.description or '',
    } for s in HomeSlider.objects.all()]

    products = [{
        'name': p.name,
        'image': request.build_absolute_uri(p.icon.url) if p.icon else '',
        'description': p.description or '',
    } for p in Product.objects.all()]

    return Response({'slider': sliders, 'product': products})


# -----------------------------------------------------------------------
# CUSTOMER LIST API — GET /api/customers/ (Admin only)
# -----------------------------------------------------------------------

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def customer_list_api(request):
    """
    Returns list of all customers. Mirrors Odoo's /app/customer/list.
    Admin only.
    """
    if not request.user.is_staff:
        return Response({'success': False, 'message': 'Admin access required.'}, status=403)

    customers = Customer.objects.filter(is_staff=False)
    data = [get_profile_data(c, request) for c in customers]
    return Response(data)
