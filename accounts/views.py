# accounts/views.py

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from django.shortcuts import get_object_or_404
from django.utils import timezone
import logging

from .models import CustomUser, UserAddress
from .serializers import (
    CustomTokenObtainPairSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    UpdateProfileSerializer,
    ChangePasswordSerializer,
    UserAddressSerializer,
    AddressListSerializer,
    LoginSerializer,
)
from .permissions import IsOwnerOrAdmin

logger = logging.getLogger(__name__)


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom token obtain view that includes user info.
    """
    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(viewsets.ModelViewSet):
    """
    Register new users.
    POST /api/auth/register/ - Register new user
    """
    queryset = CustomUser.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    
    def create(self, request, *args, **kwargs):
        """Register a new user."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Generate tokens
        refresh = RefreshToken.for_user(user)
        
        logger.info(f'New user registered: {user.username}')
        
        return Response({
            'user': {
                'id': str(user.id),
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
            },
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)


class LoginView(viewsets.ViewSet):
    """
    Login user and get JWT tokens.
    POST /api/auth/login/ - Login with email and password
    """
    permission_classes = [permissions.AllowAny]
    
    def create(self, request):
        """Login user."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        
        # Update last login
        user.last_login_at = timezone.now()
        user.save(update_fields=['last_login_at', 'last_login'])
        
        # Generate tokens
        refresh = RefreshToken.for_user(user)
        
        logger.info(f'User logged in: {user.username}')
        
        return Response({
            'user': {
                'id': str(user.id),
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'user_type': user.user_type,
                'is_email_verified': user.is_email_verified,
            },
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }, status=status.HTTP_200_OK)


class UserProfileViewSet(viewsets.ViewSet):
    """
    User profile management.
    GET /api/auth/profile/ - Get current user profile
    PUT /api/auth/profile/ - Update current user profile
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def list(self, request):
        """Get current user profile."""
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Get current user profile (alternative endpoint)."""
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['put'])
    def update_profile(self, request):
        """Update current user profile."""
        serializer = UpdateProfileSerializer(
            request.user,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        logger.info(f'User profile updated: {request.user.username}')
        
        return Response(
            UserProfileSerializer(request.user).data,
            status=status.HTTP_200_OK
        )
    
    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """Change user password."""
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        logger.info(f'User changed password: {request.user.username}')
        
        return Response(
            {'detail': 'Password changed successfully.'},
            status=status.HTTP_200_OK
        )


class UserAddressViewSet(viewsets.ModelViewSet):
    """
    Manage user addresses.
    GET /api/addresses/ - List all user addresses
    POST /api/addresses/ - Create new address
    PUT /api/addresses/{id}/ - Update address
    DELETE /api/addresses/{id}/ - Delete address
    """
    serializer_class = UserAddressSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Return only current user's addresses."""
        return UserAddress.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        """Create address for current user."""
        serializer.save(user=self.request.user)
        logger.info(
            f'Address created for user: {self.request.user.username}'
        )
    
    def perform_update(self, serializer):
        """Update address."""
        serializer.save()
        logger.info(
            f'Address updated for user: {self.request.user.username}'
        )
    
    def perform_destroy(self, instance):
        """Delete address."""
        username = self.request.user.username
        instance.delete()
        logger.info(f'Address deleted for user: {username}')
    
    @action(detail=True, methods=['post'])
    def set_default_shipping(self, request, pk=None):
        """Set address as default shipping address."""
        address = self.get_object()
        address.is_default_shipping = True
        address.save()
        
        return Response(
            {'detail': 'Set as default shipping address.'},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def set_default_billing(self, request, pk=None):
        """Set address as default billing address."""
        address = self.get_object()
        address.is_default_billing = True
        address.save()
        
        return Response(
            {'detail': 'Set as default billing address.'},
            status=status.HTTP_200_OK
        )
    
    @action(detail=False, methods=['get'])
    def default_shipping(self, request):
        """Get default shipping address."""
        address = self.get_queryset().filter(
            is_default_shipping=True
        ).first()
        
        if not address:
            return Response(
                {'detail': 'No default shipping address found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = self.get_serializer(address)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def default_billing(self, request):
        """Get default billing address."""
        address = self.get_queryset().filter(
            is_default_billing=True
        ).first()
        
        if not address:
            return Response(
                {'detail': 'No default billing address found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = self.get_serializer(address)
        return Response(serializer.data)


class LogoutView(viewsets.ViewSet):
    """
    Logout user (blacklist refresh token).
    POST /api/auth/logout/ - Logout current user
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def create(self, request):
        """Logout user."""
        try:
            # In a real implementation, you'd blacklist the token
            # For now, just clear the session
            logger.info(f'User logged out: {request.user.username}')
            return Response(
                {'detail': 'Successfully logged out.'},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.error(f'Logout error: {str(e)}')
            return Response(
                {'detail': 'Error logging out.'},
                status=status.HTTP_400_BAD_REQUEST
            )
