from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import NotFound
from customers.models import Customer
from loans.models import Loan
from customers.serializers import CustomerRegistrationSerializer
from loans.serializers import LoanDetailSerializer, LoanCreationSerializer
from .serializers import EligibilityCheckSerializer, EligibilityResponseSerializer, LoanCreateRequestSerializer
from .credit_scoring import calculate_credit_score, check_loan_eligibility
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
import math
from django.db import connection
import redis
import time

# 1. Registration API (/register)
class RegisterCustomerView(generics.CreateAPIView):
    serializer_class = CustomerRegistrationSerializer

# 2. Check Eligibility API (/check-eligibility)
class CheckEligibilityView(APIView):
    def post(self, request):
        start = time.time()
        serializer = EligibilityCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        customer_id = data['customer_id']
        loan_amount = data['loan_amount']
        interest_rate = data['interest_rate']
        tenure = data['tenure']

        # Use credit scoring
        result = check_loan_eligibility(customer_id, loan_amount, interest_rate, tenure)
        credit_score = result.get('credit_score', 0)
        eligible = result.get('eligible', False)
        reason = result.get('reason', '')
        recommended_interest_rate = result.get('recommended_interest_rate', None)

        # Apply business rules for approval and interest
        approval_status = 'rejected'
        corrected_interest_rate = float(interest_rate)
        if credit_score > 50:
            approval_status = 'approved'
        elif 30 < credit_score <= 50:
            if float(interest_rate) > 12.0:
                approval_status = 'approved'
            else:
                approval_status = 'rejected'
        elif 10 < credit_score <= 30:
            if float(interest_rate) > 16.0:
                approval_status = 'approved'
            else:
                approval_status = 'rejected'
        else:
            approval_status = 'rejected'

        # Calculate monthly installment using compound interest
        # Formula: EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)
        P = float(loan_amount)
        r = float(interest_rate) / (12 * 100)
        n = int(tenure)
        if r > 0 and n > 0:
            emi = P * r * math.pow(1 + r, n) / (math.pow(1 + r, n) - 1)
        else:
            emi = P / n if n > 0 else 0

        response_data = {
            'eligible': eligible and approval_status == 'approved',
            'reason': reason,
            'credit_score': credit_score,
            'recommended_interest_rate': recommended_interest_rate,
            'approval_status': approval_status,
            'monthly_installment': round(Decimal(emi), 2),
            'response_time_ms': int((time.time() - start) * 1000)
        }
        return Response(response_data, status=status.HTTP_200_OK)

# 3. Create Loan API (/create-loan)
class CreateLoanView(APIView):
    def post(self, request):
        serializer = LoanCreateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        customer_id = data['customer_id']
        loan_amount = data['loan_amount']
        interest_rate = data['interest_rate']
        tenure = data['tenure']
        start_date = data['start_date']
        end_date = data['end_date']

        # Check eligibility
        eligibility = check_loan_eligibility(customer_id, loan_amount, interest_rate, tenure)
        if not eligibility.get('eligible', False):
            return Response({
                'approved': False,
                'reason': eligibility.get('reason', 'Not eligible'),
                'credit_score': eligibility.get('credit_score', 0)
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            customer = Customer.objects.get(pk=customer_id)
        except Customer.DoesNotExist:
            return Response({'error': 'Customer not found'}, status=status.HTTP_404_NOT_FOUND)

        # Calculate monthly repayment (EMI)
        P = float(loan_amount)
        r = float(interest_rate) / (12 * 100)
        n = int(tenure)
        if r > 0 and n > 0:
            emi = P * r * math.pow(1 + r, n) / (math.pow(1 + r, n) - 1)
        else:
            emi = P / n if n > 0 else 0

        with transaction.atomic():
            loan = Loan.objects.create(
                customer=customer,
                loan_amount=loan_amount,
                tenure=tenure,
                interest_rate=interest_rate,
                monthly_repayment=Decimal(emi).quantize(Decimal('0.01')),
                emis_paid_on_time=0,
                start_date=start_date,
                end_date=end_date
            )
            # Update customer's current debt
            customer.current_debt += loan_amount
            customer.save()
        return Response({
            'loan_id': loan.loan_id,
            'approved': True,
            'monthly_repayment': round(Decimal(emi), 2)
        }, status=status.HTTP_201_CREATED)

# 4. View Loan API (/view-loan/<loan_id>)
class ViewLoanView(APIView):
    def get(self, request, loan_id):
        try:
            loan = Loan.objects.select_related('customer').get(pk=loan_id)
        except Loan.DoesNotExist:
            return Response({'error': 'Loan not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = LoanDetailSerializer(loan)
        return Response(serializer.data, status=status.HTTP_200_OK)

# 5. View Customer Loans API (/view-loans/<customer_id>)
class ViewCustomerLoansView(APIView):
    def get(self, request, customer_id):
        try:
            customer = Customer.objects.get(pk=customer_id)
        except Customer.DoesNotExist:
            return Response({'error': 'Customer not found'}, status=status.HTTP_404_NOT_FOUND)
        loans = Loan.objects.filter(customer=customer)
        serializer = LoanDetailSerializer(loans, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class HealthCheckView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        # DB check
        try:
            connection.ensure_connection()
            db_status = True
        except Exception:
            db_status = False
        # Redis check
        try:
            r = redis.Redis(host='redis', port=6379)
            redis_status = r.ping()
        except Exception:
            redis_status = False
        return Response({
            'database': db_status,
            'redis': redis_status,
            'status': db_status and redis_status
        })
