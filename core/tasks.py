import os
import pandas as pd
import logging
from celery import shared_task
from customers.models import Customer
from loans.models import Loan
from django.db import transaction
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '..', 'data')
CUSTOMER_FILE = os.path.join(DATA_DIR, 'customer_data.xlsx')
LOAN_FILE = os.path.join(DATA_DIR, 'loan_data.xlsx')

@shared_task
def ingest_customer_data():
    if not os.path.exists(CUSTOMER_FILE):
        logger.error(f"Customer data file not found: {CUSTOMER_FILE}")
        return 'Customer data file missing.'
    try:
        df = pd.read_excel(CUSTOMER_FILE)
    except Exception as e:
        logger.error(f"Error reading customer Excel: {e}")
        return f"Error reading customer Excel: {e}"
    customers = []
    for _, row in df.iterrows():
        try:
            phone = str(row['phone_number']).strip()
            if not phone or Customer.objects.filter(phone_number=phone).exists():
                continue  # skip duplicates
            monthly_salary = Decimal(row['monthly_salary']).quantize(Decimal('0.01'))
            approved_limit = (monthly_salary * 36 / 100000).to_integral_value(rounding=ROUND_HALF_UP) * 100000
            customers.append(Customer(
                first_name=row['first_name'].strip(),
                last_name=row['last_name'].strip(),
                age=int(row['age']),
                phone_number=phone,
                monthly_salary=monthly_salary,
                approved_limit=approved_limit,
                current_debt=Decimal(row.get('current_debt', 0)).quantize(Decimal('0.01')),
            ))
        except Exception as e:
            logger.error(f"Error processing customer row: {row} | {e}")
    if customers:
        try:
            with transaction.atomic():
                Customer.objects.bulk_create(customers, ignore_conflicts=True)
            logger.info(f"Ingested {len(customers)} customers.")
        except Exception as e:
            logger.error(f"Bulk create failed: {e}")
            return f"Bulk create failed: {e}"
    return f"Ingested {len(customers)} customers."

@shared_task
def ingest_loan_data():
    if not os.path.exists(LOAN_FILE):
        logger.error(f"Loan data file not found: {LOAN_FILE}")
        return 'Loan data file missing.'
    try:
        df = pd.read_excel(LOAN_FILE)
    except Exception as e:
        logger.error(f"Error reading loan Excel: {e}")
        return f"Error reading loan Excel: {e}"
    loans = []
    for _, row in df.iterrows():
        try:
            phone = str(row['phone_number']).strip()
            customer = Customer.objects.filter(phone_number=phone).first()
            if not customer:
                logger.warning(f"Customer not found for phone: {phone}")
                continue
            start_date = pd.to_datetime(row['start_date']).date()
            end_date = pd.to_datetime(row['end_date']).date()
            # Idempotency: skip if loan with same customer, amount, and start_date exists
            if Loan.objects.filter(customer=customer, loan_amount=row['loan_amount'], start_date=start_date).exists():
                continue
            loans.append(Loan(
                customer=customer,
                loan_amount=Decimal(row['loan_amount']).quantize(Decimal('0.01')),
                tenure=int(row['tenure']),
                interest_rate=Decimal(row['interest_rate']).quantize(Decimal('0.01')),
                monthly_repayment=Decimal(row['monthly_repayment']).quantize(Decimal('0.01')),
                emis_paid_on_time=int(row.get('emis_paid_on_time', 0)),
                start_date=start_date,
                end_date=end_date,
            ))
        except Exception as e:
            logger.error(f"Error processing loan row: {row} | {e}")
    if loans:
        try:
            with transaction.atomic():
                Loan.objects.bulk_create(loans, ignore_conflicts=True)
            logger.info(f"Ingested {len(loans)} loans.")
        except Exception as e:
            logger.error(f"Bulk create failed: {e}")
            return f"Bulk create failed: {e}"
    return f"Ingested {len(loans)} loans." 