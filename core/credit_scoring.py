from customers.models import Customer
from loans.models import Loan
from datetime import date
from decimal import Decimal

# --- Credit Scoring System ---

# 1. Past Loans Paid on Time (35% weight)
# 2. Number of Loans Taken (20% weight)
# 3. Loan Activity in Current Year (20% weight)
# 4. Loan Approved Volume vs Salary (15% weight)
# 5. Current Debt vs Approved Limit (10% weight)
# Special rules:
#   - If sum of current loans > approved limit: credit_score = 0
#   - If sum of current EMIs > 50% of monthly salary: reject loan


def calculate_credit_score(customer_id):
    """
    Calculate the credit score (0-100) for a customer based on multiple weighted factors.
    Returns an integer score.
    """
    try:
        customer = Customer.objects.get(pk=customer_id)
    except Customer.DoesNotExist:
        return 0

    loans = Loan.objects.filter(customer=customer)
    total_loans = loans.count()
    if total_loans == 0:
        # No loan history, assign a base score
        return 50

    # 1. Past Loans Paid on Time (35%)
    total_emis = sum([loan.total_emis() for loan in loans])
    emis_paid_on_time = sum([loan.emis_paid_on_time for loan in loans])
    if total_emis > 0:
        on_time_score = (emis_paid_on_time / total_emis) * 35
    else:
        on_time_score = 0

    # 2. Number of Loans Taken (20%)
    # Fewer loans = higher score, cap at 10 loans
    if total_loans >= 10:
        loan_count_score = 0
    else:
        loan_count_score = ((10 - total_loans) / 10) * 20

    # 3. Loan Activity in Current Year (20%)
    current_year = date.today().year
    recent_loans = loans.filter(start_date__year=current_year).count()
    # More recent loans = lower score, cap at 5
    if recent_loans >= 5:
        activity_score = 0
    else:
        activity_score = ((5 - recent_loans) / 5) * 20

    # 4. Loan Approved Volume vs Salary (15%)
    total_loan_amount = sum([loan.loan_amount for loan in loans])
    if customer.monthly_salary > 0:
        volume_ratio = float(total_loan_amount) / float(customer.monthly_salary)
        # Lower ratio = higher score, cap at 36x salary
        if volume_ratio >= 36:
            volume_score = 0
        else:
            volume_score = ((36 - volume_ratio) / 36) * 15
    else:
        volume_score = 0

    # 5. Current Debt vs Approved Limit (10%)
    if customer.approved_limit > 0:
        debt_ratio = float(customer.current_debt) / float(customer.approved_limit)
        # Lower ratio = higher score
        if debt_ratio >= 1:
            debt_score = 0
        else:
            debt_score = ((1 - debt_ratio) * 10)
    else:
        debt_score = 0

    # Special Rule 1: If sum of current loans > approved limit, score = 0
    if total_loan_amount > customer.approved_limit:
        return 0

    # Final score sum
    credit_score = on_time_score + loan_count_score + activity_score + volume_score + debt_score
    # Clamp to 0-100
    return int(max(0, min(100, round(credit_score))))


def check_loan_eligibility(customer_id, loan_amount, interest_rate, tenure):
    """
    Check if a customer is eligible for a new loan based on special rules and credit score.
    Returns a dict with eligibility, reason, and recommended interest rate.
    """
    try:
        customer = Customer.objects.get(pk=customer_id)
    except Customer.DoesNotExist:
        return {'eligible': False, 'reason': 'Customer not found', 'credit_score': 0}

    # Calculate current EMIs (sum of monthly_repayment for active loans)
    today = date.today()
    active_loans = Loan.objects.filter(customer=customer, start_date__lte=today, end_date__gte=today)
    current_emis = sum([loan.monthly_repayment for loan in active_loans])

    # Special Rule 2: If sum of current EMIs > 50% of monthly salary, reject
    if customer.monthly_salary > 0 and current_emis > (Decimal('0.5') * customer.monthly_salary):
        return {
            'eligible': False,
            'reason': 'Current EMIs exceed 50% of monthly salary',
            'credit_score': calculate_credit_score(customer_id)
        }

    # Special Rule 1: If sum of current loans > approved limit, reject
    total_loan_amount = sum([loan.loan_amount for loan in Loan.objects.filter(customer=customer)])
    if total_loan_amount + Decimal(loan_amount) > customer.approved_limit:
        return {
            'eligible': False,
            'reason': 'Total loan amount exceeds approved limit',
            'credit_score': calculate_credit_score(customer_id)
        }

    # Calculate credit score
    credit_score = calculate_credit_score(customer_id)
    result = {
        'credit_score': credit_score,
        'recommended_interest_rate': get_corrected_interest_rate(credit_score),
    }

    # The lower the credit score, the higher the interest rate has to be
    if credit_score > 50:
        required_rate = None
    elif credit_score > 30:
        required_rate = 12
    elif credit_score > 10:
        required_rate = 16
    else:
        return dict(result, eligible=False, reason='Credit score too low')

    if required_rate is not None and float(interest_rate) <= required_rate:
        reason = f'Interest rate must be above {required_rate}% for this credit score'
        return dict(result, eligible=False, reason=reason)

    return dict(result, eligible=True, reason='Eligible')


def get_corrected_interest_rate(credit_score):
    """
    Return a corrected interest rate based on the credit score.
    Lower score = higher interest rate, higher score = lower interest rate.
    Example mapping:
      - 80-100: -2% from base
      - 60-79: -1% from base
      - 40-59: base
      - 20-39: +2% to base
      - 0-19: +4% to base
    """
    if credit_score >= 80:
        return -2.0
    elif credit_score >= 60:
        return -1.0
    elif credit_score >= 40:
        return 0.0
    elif credit_score >= 20:
        return 2.0
    else:
        return 4.0 