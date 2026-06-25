"""
Custom permission classes for the API.

This module defines permission classes used throughout the application
to control access to resources.
"""

from rest_framework import permissions
from rest_framework.permissions import BasePermission


class IsAdminUser(permissions.BasePermission):
    """
    Allows access only to admin users.
    """
    
    def has_permission(self, request, view) -> bool:
        return request.user and request.user.is_authenticated and request.user.is_staff


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Allows access only to the owner of the object or admin users.
    """
    
    def has_object_permission(self, request, view, obj) -> bool:
        if request.user.is_staff:
            return True
        return obj.user == request.user


class IsAuthenticatedOrReadOnly(permissions.BasePermission):
    """
    Allows read-only access to unauthenticated users, but requires authentication for write operations.
    """
    
    def has_permission(self, request, view) -> bool:
        return (
            request.method in permissions.SAFE_METHODS or
            request.user and request.user.is_authenticated
        )