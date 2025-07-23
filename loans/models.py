from django.db import models
from customers.models import Customer
from datetime import date

class Loan(models.Model):
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='loans')
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2)
    tenure = models.IntegerField(help_text='Tenure in months')
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    monthly_repayment = models.DecimalField(max_digits=12, decimal_places=2)
    emis_paid_on_time = models.IntegerField(default=0)
    start_date = models.DateField()
    end_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Loan'
        verbose_name_plural = 'Loans'

    def __str__(self):
        return f"Loan {self.loan_id} for {self.customer}"

    def total_emis(self):
        return self.tenure

    def remaining_emis(self):
        # Calculate EMIs left based on today's date and start_date
        if date.today() < self.start_date:
            return self.tenure
        months_passed = (date.today().year - self.start_date.year) * 12 + (date.today().month - self.start_date.month)
        return max(self.tenure - months_passed, 0)

    def is_active(self):
        return self.start_date <= date.today() <= self.end_date
