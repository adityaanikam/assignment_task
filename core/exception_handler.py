from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework.response import Response
from rest_framework import status
from .exceptions import (
    CreditScoreCalculationError, LoanEligibilityError,
    InsufficientCreditError, InvalidLoanParametersError
)

def custom_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is not None:
        # Standardize DRF errors
        return Response({
            "success": False,
            "error": {
                "type": exc.__class__.__name__,
                "message": response.data,
                "code": response.status_code
            }
        }, status=response.status_code)
    # Custom business logic errors
    if isinstance(exc, CreditScoreCalculationError):
        return Response({
            "success": False,
            "error": {
                "type": "CreditScoreCalculationError",
                "message": str(exc),
                "code": 5001
            }
        }, status=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, LoanEligibilityError):
        return Response({
            "success": False,
            "error": {
                "type": "LoanEligibilityError",
                "message": str(exc),
                "code": 5002
            }
        }, status=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, InsufficientCreditError):
        return Response({
            "success": False,
            "error": {
                "type": "InsufficientCreditError",
                "message": str(exc),
                "code": 5003
            }
        }, status=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, InvalidLoanParametersError):
        return Response({
            "success": False,
            "error": {
                "type": "InvalidLoanParametersError",
                "message": str(exc),
                "code": 5004
            }
        }, status=status.HTTP_400_BAD_REQUEST)
    # Database connection errors
    from django.db import DatabaseError
    if isinstance(exc, DatabaseError):
        return Response({
            "success": False,
            "error": {
                "type": "DatabaseError",
                "message": "A database error occurred.",
                "code": 5005
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    # Fallback
    return Response({
        "success": False,
        "error": {
            "type": exc.__class__.__name__,
            "message": str(exc),
            "code": 5000
        }
    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR) 