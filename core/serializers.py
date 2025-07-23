from rest_framework import serializers

class EligibilityCheckSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    tenure = serializers.IntegerField()

class EligibilityResponseSerializer(serializers.Serializer):
    eligible = serializers.BooleanField()
    reason = serializers.CharField()
    credit_score = serializers.IntegerField()
    recommended_interest_rate = serializers.FloatField(required=False)
    approval_status = serializers.CharField(required=False)
    monthly_installment = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)

class LoanCreateRequestSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    tenure = serializers.IntegerField()
    start_date = serializers.DateField()
    end_date = serializers.DateField() 