# accounts/serializers.py

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import CustomUser, UserAddress


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom token serializer that adds user info to the response.
    """
    
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Add user info to response
        data['user'] = {
            'id': str(self.user.id),
            'username': self.user.username,
            'email': self.user.email,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'user_type': self.user.user_type,
            'is_email_verified': self.user.is_email_verified,
        }
        
        return data


class RegisterSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.
    """
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = CustomUser
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'password',
            'password2',
        )
        extra_kwargs = {
            'first_name': {'required': True},
            'last_name': {'required': True},
        }
    
    def validate(self, attrs):
        """Validate that passwords match."""
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {'password': 'Passwords do not match.'}
            )
        return attrs
    
    def create(self, validated_data):
        """Create user with hashed password."""
        validated_data.pop('password2')
        
        user = CustomUser.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            phone_number=validated_data.get('phone_number', ''),
            password=validated_data['password'],
            user_type='CUSTOMER',  # New users are always customers
        )
        
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for user profile information.
    """
    addresses = serializers.SerializerMethodField()
    
    class Meta:
        model = CustomUser
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'bio',
            'profile_picture',
            'user_type',
            'is_email_verified',
            'created_at',
            'updated_at',
            'addresses',
        )
        read_only_fields = (
            'id',
            'user_type',
            'created_at',
            'updated_at',
            'is_email_verified',
        )
    
    def get_addresses(self, obj):
        """Get all addresses for the user."""
        addresses = obj.addresses.all()
        return UserAddressSerializer(addresses, many=True).data


class UpdateProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for updating user profile.
    """
    
    class Meta:
        model = CustomUser
        fields = (
            'first_name',
            'last_name',
            'phone_number',
            'bio',
            'profile_picture',
        )


class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer for changing password.
    """
    old_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    new_password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    def validate(self, attrs):
        """Validate that new passwords match and old password is correct."""
        if attrs['new_password'] != attrs['new_password2']:
            raise serializers.ValidationError(
                {'new_password': 'Passwords do not match.'}
            )
        return attrs
    
    def validate_old_password(self, value):
        """Validate that old password is correct."""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError(
                'Old password is incorrect.'
            )
        return value
    
    def save(self, **kwargs):
        """Update the user's password."""
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user


class UserAddressSerializer(serializers.ModelSerializer):
    """
    Serializer for user addresses.
    """
    full_address = serializers.ReadOnlyField()
    
    class Meta:
        model = UserAddress
        fields = (
            'id',
            'address_type',
            'first_name',
            'last_name',
            'phone_number',
            'street_address',
            'street_address_2',
            'city',
            'state',
            'zip_code',
            'country',
            'is_default_shipping',
            'is_default_billing',
            'full_address',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at', 'full_address')
    
    def validate_phone_number(self, value):
        """Validate phone number format."""
        if not value.replace('+', '').replace('-', '').isdigit():
            raise serializers.ValidationError(
                'Phone number must contain only digits, +, or -'
            )
        return value


class AddressListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for address lists.
    """
    
    class Meta:
        model = UserAddress
        fields = (
            'id',
            'address_type',
            'first_name',
            'last_name',
            'city',
            'state',
            'is_default_shipping',
            'is_default_billing',
        )


class LoginSerializer(serializers.Serializer):
    """
    Serializer for login (email and password).
    """
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'}
    )
    
    def validate(self, attrs):
        """Authenticate user with email and password."""
        email = attrs.get('email')
        password = attrs.get('password')
        
        # Get user by email
        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            raise serializers.ValidationError(
                'Invalid email or password.'
            )
        
        # Authenticate with username
        user = authenticate(username=user.username, password=password)
        
        if not user:
            raise serializers.ValidationError(
                'Invalid email or password.'
            )
        
        attrs['user'] = user
        return attrs
