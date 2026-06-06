"""
Accounts Forms
==============
Django forms for login, signup, and profile update.
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Customer


class CustomerSignupForm(UserCreationForm):
    """
    Registration form for new customers.
    Mirrors Odoo's signup form with extra fields.
    """
    first_name = forms.CharField(
        max_length=100, required=True,
        widget=forms.TextInput(attrs={'placeholder': 'First Name', 'class': 'form-control'})
    )
    last_name = forms.CharField(
        max_length=100, required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Last Name', 'class': 'form-control'})
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'placeholder': 'Email Address', 'class': 'form-control'})
    )
    mobile = forms.CharField(
        max_length=15, required=True,
        widget=forms.TextInput(attrs={'placeholder': 'Mobile Number', 'class': 'form-control'})
    )
    address = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'placeholder': 'Address', 'class': 'form-control', 'rows': 2})
    )
    rate = forms.DecimalField(
        required=True, min_value=0,
        widget=forms.NumberInput(attrs={'placeholder': 'Rate per Litre (₹)', 'class': 'form-control'})
    )
    regular_qty = forms.DecimalField(
        required=True, min_value=0,
        widget=forms.NumberInput(attrs={'placeholder': 'Daily Quantity (Litres)', 'class': 'form-control', 'step': '0.5'})
    )
    pay_based = forms.ChoiceField(
        choices=[('daily', 'Daily'), ('monthly', 'Monthly')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    start_date = forms.DateTimeField(
        required=True,
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'})
    )

    class Meta:
        model = Customer
        fields = ['username', 'first_name', 'last_name', 'email', 'mobile',
                  'address', 'rate', 'regular_qty', 'pay_based', 'start_date',
                  'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Username'})
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm Password'})


class CustomerLoginForm(AuthenticationForm):
    """Standard login form."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Username or Email'})
        self.fields['password'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password'})


class CustomerProfileUpdateForm(forms.ModelForm):
    """Form to update customer profile info."""
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'email', 'mobile', 'address', 'profile_image']
        widgets = {
            'first_name':  forms.TextInput(attrs={'class': 'form-control'}),
            'last_name':   forms.TextInput(attrs={'class': 'form-control'}),
            'email':       forms.EmailInput(attrs={'class': 'form-control'}),
            'mobile':      forms.TextInput(attrs={'class': 'form-control'}),
            'address':     forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'profile_image': forms.FileInput(attrs={'class': 'form-control'}),
        }
