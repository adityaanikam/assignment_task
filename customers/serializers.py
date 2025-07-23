from rest_framework import serializers
from .models import Customer
import re

class CustomerRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            'customer_id', 'first_name', 'last_name', 'age', 'phone_number', 'monthly_salary', 'approved_limit', 'current_debt', 'created_at', 'updated_at'
        ]
        read_only_fields = ['customer_id', 'approved_limit', 'current_debt', 'created_at', 'updated_at']

    def validate_phone_number(self, value):
        # Simple phone validation: 10-15 digits, can start with +
        if not re.match(r'^(\+\d{1,3})?\d{10,15}$', value):
            raise serializers.ValidationError('Invalid phone number format.')
        return value

    def validate_age(self, value):
        if not (18 <= value <= 100):
            raise serializers.ValidationError('Age must be between 18 and 100.')
        return value

    def validate_monthly_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError('Monthly salary must be positive.')
        return value

    def create(self, validated_data):
        monthly_salary = validated_data['monthly_salary']
        approved_limit = round((monthly_salary * 36) / 100000) * 100000
        validated_data['approved_limit'] = approved_limit
        return super().create(validated_data)

class CustomerDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            'customer_id', 'first_name', 'last_name', 'age', 'phone_number', 'monthly_salary', 'approved_limit', 'current_debt', 'created_at', 'updated_at'
        ]
        read_only_fields = fields 