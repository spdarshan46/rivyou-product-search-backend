"""
Views for user authentication and management.

Implements JWT-based authentication with registration, login, and logout endpoints.
"""

from typing import Dict, Any
from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from .serializers import (
    UserRegistrationSerializer,
    UserLoginSerializer,
    UserLogoutSerializer,
    ChangePasswordSerializer,
    UserSerializer
)
from .services import UserService


class RegisterView(APIView):
    """
    User registration endpoint.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    def post(self, request):
        """
        Register a new user.
        
        Args:
            request: HTTP request with user registration data
            
        Returns:
            Response with user data and JWT tokens
        """
        serializer = UserRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = UserService.create_user(serializer.validated_data)
        
        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'user': UserSerializer(user).data,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'message': 'User registered successfully.'
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """
    User login endpoint.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    def post(self, request):
        """
        Authenticate user and return JWT tokens.
        
        Args:
            request: HTTP request with login credentials
            
        Returns:
            Response with user data and JWT tokens
        """
        serializer = UserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        return Response({
            'user': UserSerializer(serializer.validated_data['user']).data,
            'refresh': serializer.validated_data['refresh'],
            'access': serializer.validated_data['access'],
            'message': 'Login successful.'
        }, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """
    User logout endpoint.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """
        Logout user by blacklisting the refresh token.
        
        Args:
            request: HTTP request with refresh token
            
        Returns:
            Response confirming logout
        """
        serializer = UserLogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Blacklist the refresh token
        try:
            refresh_token = RefreshToken(serializer.validated_data['refresh'])
            refresh_token.blacklist()
        except Exception:
            pass  # Token might already be blacklisted
        
        return Response({
            'message': 'Logout successful.'
        }, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    """
    Change user password endpoint.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """
        Change the authenticated user's password.
        
        Args:
            request: HTTP request with old and new passwords
            
        Returns:
            Response confirming password change
        """
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        old_password = serializer.validated_data['old_password']
        new_password = serializer.validated_data['new_password']
        
        if not UserService.change_password(user, old_password, new_password):
            return Response({
                'error': 'Old password is incorrect.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'message': 'Password changed successfully.'
        }, status=status.HTTP_200_OK)


class UserProfileView(APIView):
    """
    User profile management endpoint.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """
        Get the authenticated user's profile.
        
        Args:
            request: HTTP request
            
        Returns:
            Response with user profile data
        """
        return Response({
            'user': UserSerializer(request.user).data
        }, status=status.HTTP_200_OK)
    
    def put(self, request):
        """
        Update the authenticated user's profile.
        
        Args:
            request: HTTP request with updated user data
            
        Returns:
            Response with updated user profile
        """
        user = UserService.update_user(request.user, request.data)
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Profile updated successfully.'
        }, status=status.HTTP_200_OK)


class TokenRefreshView(TokenRefreshView):
    """
    Refresh JWT token endpoint.
    """
    pass