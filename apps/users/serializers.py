"""
Serializers for user authentication and management.

Handles validation, serialization, and deserialization of user data.
"""

from typing import Dict, Any
from django.contrib.auth import authenticate
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import User


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model with full information.
    """
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name',
            'full_name', 'phone_number', 'bio', 'date_joined',
            'is_active', 'is_verified', 'is_staff'
        )
        read_only_fields = ('date_joined', 'is_active', 'is_verified')
    
    def get_full_name(self, obj: User) -> str:
        return obj.full_name


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration with password validation.
    """
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'password', 'password_confirm',
            'first_name', 'last_name', 'phone_number'
        )
    
    def validate_email(self, value: str) -> str:
        """
        Validate that email is unique.
        """
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value
    
    def validate_username(self, value: str) -> str:
        """
        Validate that username is unique and meets requirements.
        """
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        if len(value) < 3:
            raise serializers.ValidationError("Username must be at least 3 characters long.")
        return value
    
    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that password and password_confirm match.
        """
        if data.get('password') != data.get('password_confirm'):
            raise serializers.ValidationError({
                'password_confirm': "Passwords do not match."
            })
        return data
    
    def create(self, validated_data: Dict[str, Any]) -> User:
        """
        Create a new user with validated data.
        """
        # Remove password_confirm before creating user
        validated_data.pop('password_confirm')
        
        # Create user with hashed password
        user = User.objects.create_user(**validated_data)
        return user


class UserLoginSerializer(serializers.Serializer):
    """
    Serializer for user login with email/username and password.
    """
    username = serializers.CharField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate user credentials and generate JWT tokens.
        """
        username = data.get('username')
        password = data.get('password')
        
        # Try to authenticate with username
        user = authenticate(username=username, password=password)
        
        # If not found, try with email
        if not user:
            try:
                user_obj = User.objects.get(email=username)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass
        
        if not user:
            raise serializers.ValidationError({
                'error': 'Invalid username/email or password.'
            })
        
        if not user.is_active:
            raise serializers.ValidationError({
                'error': 'This account is inactive.'
            })
        
        # Generate tokens
        refresh = RefreshToken.for_user(user)
        
        data['user'] = user
        data['refresh'] = str(refresh)
        data['access'] = str(refresh.access_token)
        
        return data


class UserLogoutSerializer(serializers.Serializer):
    """
    Serializer for user logout.
    """
    refresh = serializers.CharField(required=True)
    
    def validate_refresh(self, value: str) -> str:
        """
        Validate the refresh token.
        """
        try:
            RefreshToken(value)
        except Exception:
            raise serializers.ValidationError("Invalid refresh token.")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer for changing user password.
    """
    old_password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )
    
    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that new passwords match.
        """
        if data.get('new_password') != data.get('new_password_confirm'):
            raise serializers.ValidationError({
                'new_password_confirm': "Passwords do not match."
            })
        return data