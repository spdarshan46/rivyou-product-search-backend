"""
Custom exception handlers for the Django REST Framework.

This module provides centralized error handling for the API,
ensuring consistent error responses across all endpoints.
"""

from typing import Dict, Any, Optional
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError


def custom_exception_handler(exc: Exception, context: Dict[str, Any]) -> Optional[Response]:
    """
    Custom exception handler for consistent error responses.

    Args:
        exc: The exception instance
        context: The context of the view that raised the exception

    Returns:
        A Response object with standardized error format, or None if not handled
    """
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)

    if response is not None:
        # If the response is from DRF, format it consistently
        return _format_drf_response(response, exc)
    
    # Handle Django-specific exceptions
    if isinstance(exc, DjangoValidationError):
        return _format_validation_error(exc)
    
    if isinstance(exc, IntegrityError):
        return _format_integrity_error(exc)
    
    # Handle unexpected errors
    return _format_unexpected_error(exc)


def _format_drf_response(response: Response, exc: Exception) -> Response:
    """
    Format DRF exception responses consistently.
    """
    data = {
        'error': True,
        'status_code': response.status_code,
        'detail': response.data,
        'type': exc.__class__.__name__
    }
    response.data = data
    return response


def _format_validation_error(exc: DjangoValidationError) -> Response:
    """
    Format Django validation errors.
    """
    return Response(
        {
            'error': True,
            'status_code': status.HTTP_400_BAD_REQUEST,
            'detail': exc.message_dict if hasattr(exc, 'message_dict') else str(exc),
            'type': 'ValidationError'
        },
        status=status.HTTP_400_BAD_REQUEST
    )


def _format_integrity_error(exc: IntegrityError) -> Response:
    """
    Format database integrity errors.
    """
    return Response(
        {
            'error': True,
            'status_code': status.HTTP_400_BAD_REQUEST,
            'detail': 'Database integrity error. Please check your data.',
            'type': 'IntegrityError'
        },
        status=status.HTTP_400_BAD_REQUEST
    )


def _format_unexpected_error(exc: Exception) -> Response:
    """
    Format unexpected errors (500 Internal Server Error).
    """
    return Response(
        {
            'error': True,
            'status_code': status.HTTP_500_INTERNAL_SERVER_ERROR,
            'detail': 'An unexpected error occurred. Please try again later.',
            'type': 'ServerError'
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR
    )