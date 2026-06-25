"""
Business logic services for user management.

Contains all business logic related to user operations,
keeping views thin and focused on HTTP concerns.
"""

from typing import Optional, Dict, Any
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import User
from .serializers import UserRegistrationSerializer


class UserService:
    """
    Service class for user-related operations.
    """
    
    @staticmethod
    def create_user(data: Dict[str, Any]) -> User:
        """
        Create a new user with the given data.
        
        Args:
            data: User registration data
            
        Returns:
            Created User instance
            
        Raises:
            ValidationError: If the data is invalid
        """
        serializer = UserRegistrationSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        return serializer.save()
    
    @staticmethod
    def authenticate_user(username: str, password: str) -> Optional[User]:
        """
        Authenticate a user with username/email and password.
        
        Args:
            username: Username or email
            password: Password
            
        Returns:
            Authenticated User or None
        """
        # Try username first
        user = authenticate(username=username, password=password)
        
        # If not found, try email
        if not user:
            try:
                user_obj = User.objects.get(email=username)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass
        
        return user
    
    @staticmethod
    def get_user_by_id(user_id: int) -> Optional[User]:
        """
        Get a user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            User instance or None
        """
        try:
            return User.objects.get(id=user_id, is_active=True)
        except User.DoesNotExist:
            return None
    
    @staticmethod
    def get_user_by_email(email: str) -> Optional[User]:
        """
        Get a user by email.
        
        Args:
            email: User email
            
        Returns:
            User instance or None
        """
        try:
            return User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            return None
    
    @staticmethod
    def update_user(user: User, data: Dict[str, Any]) -> User:
        """
        Update a user's information.
        
        Args:
            user: User instance to update
            data: Update data
            
        Returns:
            Updated User instance
        """
        for field, value in data.items():
            if hasattr(user, field):
                setattr(user, field, value)
        user.save()
        return user
    
    @staticmethod
    def change_password(user: User, old_password: str, new_password: str) -> bool:
        """
        Change a user's password.
        
        Args:
            user: User instance
            old_password: Current password
            new_password: New password
            
        Returns:
            True if password was changed, False otherwise
        """
        if not user.check_password(old_password):
            return False
        
        user.set_password(new_password)
        user.save()
        return True
    
    @staticmethod
    def deactivate_user(user: User) -> None:
        """
        Deactivate a user account.
        
        Args:
            user: User instance to deactivate
        """
        user.is_active = False
        user.save()