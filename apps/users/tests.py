"""
Unit tests for user authentication and management.
"""

from typing import Dict, Any
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class UserAuthenticationTests(TestCase):
    """
    Test cases for user authentication endpoints.
    """
    
    def setUp(self) -> None:
        """Set up test data."""
        self.client = APIClient()
        self.user_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'TestPassword123!',
            'password_confirm': 'TestPassword123!',
            'first_name': 'Test',
            'last_name': 'User'
        }
        self.register_url = reverse('register')
        self.login_url = reverse('login')
        self.logout_url = reverse('logout')
        self.profile_url = reverse('profile')
    
    def test_user_registration_success(self) -> None:
        """
        Test successful user registration.
        """
        response = self.client.post(self.register_url, self.user_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue('access' in response.data)
        self.assertTrue('refresh' in response.data)
        self.assertEqual(response.data['user']['username'], self.user_data['username'])
        self.assertEqual(response.data['user']['email'], self.user_data['email'])
        self.assertEqual(User.objects.count(), 1)
    
    def test_user_registration_duplicate_email(self) -> None:
        """
        Test user registration with duplicate email.
        """
        # Create first user
        self.client.post(self.register_url, self.user_data, format='json')
        
        # Try to create second user with same email
        response = self.client.post(self.register_url, self.user_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue('email' in response.data['detail'])
    
    def test_user_registration_password_mismatch(self) -> None:
        """
        Test user registration with mismatched passwords.
        """
        data = self.user_data.copy()
        data['password_confirm'] = 'DifferentPassword123!'
        
        response = self.client.post(self.register_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue('password_confirm' in response.data['detail'])
    
    def test_user_registration_weak_password(self) -> None:
        """
        Test user registration with weak password.
        """
        data = self.user_data.copy()
        data['password'] = '123'
        data['password_confirm'] = '123'
        
        response = self.client.post(self.register_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_user_login_success(self) -> None:
        """
        Test successful user login.
        """
        # Register user first
        self.client.post(self.register_url, self.user_data, format='json')
        
        # Login
        response = self.client.post(self.login_url, {
            'username': self.user_data['username'],
            'password': self.user_data['password']
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue('access' in response.data)
        self.assertTrue('refresh' in response.data)
    
    def test_user_login_with_email(self) -> None:
        """
        Test user login with email instead of username.
        """
        # Register user first
        self.client.post(self.register_url, self.user_data, format='json')
        
        # Login with email
        response = self.client.post(self.login_url, {
            'username': self.user_data['email'],
            'password': self.user_data['password']
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue('access' in response.data)
    
    def test_user_login_invalid_credentials(self) -> None:
        """
        Test user login with invalid credentials.
        """
        response = self.client.post(self.login_url, {
            'username': 'wronguser',
            'password': 'wrongpassword'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue('error' in response.data['detail'])
    
    def test_user_logout_success(self) -> None:
        """
        Test successful user logout.
        """
        # Register and login user
        self.client.post(self.register_url, self.user_data, format='json')
        login_response = self.client.post(self.login_url, {
            'username': self.user_data['username'],
            'password': self.user_data['password']
        }, format='json')
        
        # Logout
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {login_response.data["access"]}')
        response = self.client.post(self.logout_url, {
            'refresh': login_response.data['refresh']
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Logout successful.')
    
    def test_user_profile_view(self) -> None:
        """
        Test getting user profile.
        """
        # Register and login user
        self.client.post(self.register_url, self.user_data, format='json')
        login_response = self.client.post(self.login_url, {
            'username': self.user_data['username'],
            'password': self.user_data['password']
        }, format='json')
        
        # Get profile
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {login_response.data["access"]}')
        response = self.client.get(self.profile_url, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['username'], self.user_data['username'])
        self.assertEqual(response.data['user']['email'], self.user_data['email'])
    
    def test_user_profile_update(self) -> None:
        """
        Test updating user profile.
        """
        # Register and login user
        self.client.post(self.register_url, self.user_data, format='json')
        login_response = self.client.post(self.login_url, {
            'username': self.user_data['username'],
            'password': self.user_data['password']
        }, format='json')
        
        # Update profile
        update_data = {
            'first_name': 'Updated',
            'last_name': 'Name'
        }
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {login_response.data["access"]}')
        response = self.client.put(self.profile_url, update_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['first_name'], 'Updated')
        self.assertEqual(response.data['user']['last_name'], 'Name')
    
    def test_change_password_success(self) -> None:
        """
        Test successful password change.
        """
        # Register and login user
        self.client.post(self.register_url, self.user_data, format='json')
        login_response = self.client.post(self.login_url, {
            'username': self.user_data['username'],
            'password': self.user_data['password']
        }, format='json')
        
        # Change password
        change_password_data = {
            'old_password': self.user_data['password'],
            'new_password': 'NewPassword123!',
            'new_password_confirm': 'NewPassword123!'
        }
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {login_response.data["access"]}')
        response = self.client.post(reverse('change_password'), change_password_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Password changed successfully.')
        
        # Try to login with new password
        login_response = self.client.post(self.login_url, {
            'username': self.user_data['username'],
            'password': 'NewPassword123!'
        }, format='json')
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)