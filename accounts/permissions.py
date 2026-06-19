from rest_framework import permissions


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Permission to check if user is the object owner or an admin.
    """
    
    def has_object_permission(self, request, view, obj):
        """Check if user is the owner or admin."""
        if request.user and request.user.is_staff:
            return True
        return obj.user == request.user


class IsAdmin(permissions.BasePermission):
    """
    Permission to check if user is an admin.
    """
    
    def has_permission(self, request, view):
        """Check if user is admin."""
        return (
            request.user and
            request.user.is_authenticated and
            request.user.is_staff
        )


class IsCustomer(permissions.BasePermission):
    """
    Permission to check if user is a customer.
    """
    
    def has_permission(self, request, view):
        """Check if user is a customer."""
        return (
            request.user and
            request.user.is_authenticated and
            request.user.user_type == 'CUSTOMER'
        )


class IsOwner(permissions.BasePermission):
    """
    Permission to check if user is the object owner.
    """
    
    def has_object_permission(self, request, view, obj):
        """Check if user is the owner."""
        return obj.user == request.user