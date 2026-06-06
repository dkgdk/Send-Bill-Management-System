"""
Homepage Views & URLs
======================
"""
from django.shortcuts import render
from .models import HomeSlider, Product
from django.urls import path


def homepage_view(request):
    sliders = HomeSlider.objects.all()
    products = Product.objects.all()
    return render(request, 'homepage/home.html', {'sliders': sliders, 'products': products})


urlpatterns = [
    path('', homepage_view, name='homepage'),
]
