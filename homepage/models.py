"""
Homepage Models
===============
Mirrors Odoo's 'homepage' and 'homepage.products' models.
Used to manage the mobile app / website homepage content.
"""

from django.db import models


class HomeSlider(models.Model):
    """
    Slider images shown on the homepage/app.
    Mirrors Odoo's 'homepage' model.
    """
    name = models.CharField(max_length=200, verbose_name="Slide Title")
    image = models.ImageField(upload_to='sliders/', blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Home Slider"
        verbose_name_plural = "Home Sliders"
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class Product(models.Model):
    """
    Products displayed on the homepage/app.
    Mirrors Odoo's 'homepage.products' model.
    """
    name = models.CharField(max_length=200, verbose_name="Product Name")
    icon = models.ImageField(upload_to='products/', blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ['-created_at']

    def __str__(self):
        return self.name
