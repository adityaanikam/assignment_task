from rest_framework import serializers
from .models import Loan
from customers.models import Customer
from customers.serializers import CustomerDetailSerializer
import re
from decimal import Decimal

class LoanEligibilitySerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('1.00'))
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal('1.00'), max_value=Decimal('100.00'))
    tenure = serializers.IntegerField(min_value=1, max_value=360)

    def validate_customer_id(self, value):
        if not Customer.objects.filter(pk=value).exists():
            raise serializers.ValidationError('Customer does not exist.')
        return value

class LoanCreationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Loan
        fields = [
            'loan_id', 'customer', 'loan_amount', 'tenure', 'interest_rate', 'monthly_repayment',
            'emis_paid_on_time', 'start_date', 'end_date', 'created_at', 'updated_at'
        ]
        read_only_fields = ['loan_id', 'created_at', 'updated_at']

    def validate_loan_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('Loan amount must be positive.')
        return value

    def validate_tenure(self, value):
        if value <= 0 or value > 360:
            raise serializers.ValidationError('Tenure must be between 1 and 360 months.')
        return value

    def validate_interest_rate(self, value):
        if not (1 <= value <= 100):
            raise serializers.ValidationError('Interest rate must be between 1% and 100%.')
        return value

class LoanDetailSerializer(serializers.ModelSerializer):
    customer = CustomerDetailSerializer(read_only=True)
    repayments_left = serializers.SerializerMethodField()

    class Meta:
        model = Loan
        fields = '__all__'

    def get_repayments_left(self, obj):
        return obj.remaining_emis()

class LoanListSerializer(serializers.ModelSerializer):
    repayments_left = serializers.SerializerMethodField()
    class Meta:
        model = Loan
        fields = [
            'loan_id', 'loan_amount', 'tenure', 'interest_rate', 'monthly_repayment',
            'repayments_left', 'start_date', 'end_date', 'created_at', 'updated_at'
        ]

    def get_repayments_left(self, obj):
        return obj.remaining_emis() 