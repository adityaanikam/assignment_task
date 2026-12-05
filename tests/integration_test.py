import pytest
from rest_framework.test import APIClient
from django.urls import reverse
from customers.models import Customer
from loans.models import Loan
from datetime import date, timedelta

@pytest.mark.django_db
def test_full_credit_approval_flow():
    client = APIClient()
    # 1. Register customer
    reg_resp = client.post(reverse('register-customer'), {
        "first_name": "Alice",
        "last_name": "Smith",
        "age": 35,
        "phone_number": "8888888888",
        "monthly_salary": 60000
    }, format='json')
    assert reg_resp.status_code == 201
    customer_id = reg_resp.data['customer_id']

    # 2. Check eligibility: a new customer has a score of 50, so needs more than 12%
    low_rate = {"customer_id": customer_id, "loan_amount": 120000, "interest_rate": 12.0, "tenure": 12}
    low_resp = client.post(reverse('check-eligibility'), low_rate, format='json')
    assert low_resp.data['eligible'] is False
    today = date.today()
    low_create = client.post(reverse('create-loan'), dict(
        low_rate, start_date=today, end_date=today + timedelta(days=365)
    ), format='json')
    assert low_create.status_code == 400

    elig_resp = client.post(reverse('check-eligibility'), dict(low_rate, interest_rate=13.0), format='json')
    assert elig_resp.status_code == 200
    assert elig_resp.data['eligible'] is True

    # 3. Create loan
    create_resp = client.post(reverse('create-loan'), {
        "customer_id": customer_id,
        "loan_amount": 120000,
        "interest_rate": 13.0,
        "tenure": 12,
        "start_date": today,
        "end_date": today + timedelta(days=365)
    }, format='json')
    assert create_resp.status_code == 201
    loan_id = create_resp.data['loan_id']

    # 4. View loan
    view_resp = client.get(reverse('view-loan', args=[loan_id]))
    assert view_resp.status_code == 200
    assert view_resp.data['loan_id'] == loan_id
    assert view_resp.data['customer']['customer_id'] == customer_id

    # 5. View customer loans
    loans_resp = client.get(reverse('view-customer-loans', args=[customer_id]))
    assert loans_resp.status_code == 200
    assert any(l['loan_id'] == loan_id for l in loans_resp.data)

    # 6. Health check
    health_resp = client.get(reverse('health-check'))
    assert health_resp.status_code == 200
    assert health_resp.data['status'] is True 