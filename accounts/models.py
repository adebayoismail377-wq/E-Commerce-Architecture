# accounts/models.py

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
import uuid

class CustomUser(AbstractUser):
    """
    Custom user model extending Django's built-in User model.
    Adds additional fields specific to ecommerce.
    """
    
    USER_TYPE_CHOICES = [
        ('CUSTOMER', 'Customer'),
        ('ADMIN', 'Admin'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Email (unique and required)
    email = models.EmailField(unique=True)
    
    # Phone number
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message='Phone number must be entered in the format: "+999999999". Up to 15 digits allowed.'
    )
    phone_number = models.CharField(
        validators=[phone_regex],
        max_length=17,
        blank=True,
        null=True
    )
    
    # User type
    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPE_CHOICES,
        default='CUSTOMER'
    )
    
       
    # Biographical info
    bio = models.TextField(blank=True, null=True, max_length=500)
    
    # Account status
    is_email_verified = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['username']),
            models.Index(fields=['user_type']),
        ]
    
    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"
    
    def is_admin(self):
        return self.user_type == 'ADMIN'
    
    def is_customer(self):
        return self.user_type == 'CUSTOMER'


class UserAddress(models.Model):
    """
    Model to store user addresses for shipping and billing.
    Users can have multiple addresses.
    """
    
    ADDRESS_TYPE_CHOICES = [
        ('SHIPPING', 'Shipping'),
        ('BILLING', 'Billing'),
        ('BOTH', 'Both Shipping and Billing'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # User relationship
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='addresses'
    )
    
    # Address information
    address_type = models.CharField(
        max_length=20,
        choices=ADDRESS_TYPE_CHOICES,
        default='BOTH'
    )
    
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=17)
    
    # Address fields
    street_address = models.CharField(max_length=255)
    street_address_2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    zip_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100)
    
    # Default address flags
    is_default_shipping = models.BooleanField(default=False)
    is_default_billing = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'user_addresses'
        verbose_name = 'User Address'
        verbose_name_plural = 'User Addresses'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'address_type']),
            models.Index(fields=['user', 'is_default_shipping']),
            models.Index(fields=['user', 'is_default_billing']),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.city}, {self.state}"
    
    @property
    def full_address(self):
        """Returns the complete address as a string."""
        address = f"{self.street_address}"
        if self.street_address_2:
            address += f", {self.street_address_2}"
        address += f", {self.city}, {self.state} {self.zip_code}, {self.country}"
        return address
    
    def save(self, *args, **kwargs):
        """
        Override save to ensure only one default address per type.
        """
        # If this is set as default shipping, unset others
        if self.is_default_shipping:
            UserAddress.objects.filter(
                user=self.user,
                is_default_shipping=True
            ).exclude(id=self.id).update(is_default_shipping=False)
        
        # If this is set as default billing, unset others
        if self.is_default_billing:
            UserAddress.objects.filter(
                user=self.user,
                is_default_billing=True
            ).exclude(id=self.id).update(is_default_billing=False)
        
        super().save(*args, **kwargs)
