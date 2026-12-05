import os
import pandas as pd
import logging
from celery import shared_task
from customers.models import Customer
from loans.models import Loan
from django.core.management.color import no_style
from django.db import connection, transaction
from decimal import Decimal

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
CUSTOMER_FILE = os.path.join(DATA_DIR, 'customer_data.xlsx')
LOAN_FILE = os.path.join(DATA_DIR, 'loan_data.xlsx')


def to_money(value):
    return Decimal(str(value)).quantize(Decimal('0.01'))


def reset_sequences(model):
    # Rows are inserted with the ids from the sheet, so move the id sequence past them
    statements = connection.ops.sequence_reset_sql(no_style(), [model])
    with connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)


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
    existing_ids = set(Customer.objects.values_list('customer_id', flat=True))
    existing_phones = set(Customer.objects.values_list('phone_number', flat=True))
    for _, row in df.iterrows():
        try:
            customer_id = int(row['Customer ID'])
            phone = str(row['Phone Number']).strip()
            if customer_id in existing_ids or phone in existing_phones:
                continue  # skip duplicates
            customers.append(Customer(
                customer_id=customer_id,
                first_name=row['First Name'].strip(),
                last_name=row['Last Name'].strip(),
                age=int(row['Age']),
                phone_number=phone,
                monthly_salary=to_money(row['Monthly Salary']),
                approved_limit=to_money(row['Approved Limit']),
            ))
        except Exception as e:
            logger.error(f"Error processing customer row: {row} | {e}")
    if customers:
        try:
            with transaction.atomic():
                Customer.objects.bulk_create(customers, ignore_conflicts=True)
                reset_sequences(Customer)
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
            customer_id = int(row['Customer ID'])
            customer = Customer.objects.filter(pk=customer_id).first()
            if not customer:
                logger.warning(f"Customer not found: {customer_id}")
                continue
            loan_amount = to_money(row['Loan Amount'])
            start_date = pd.to_datetime(row['Date of Approval']).date()
            end_date = pd.to_datetime(row['End Date']).date()
            # Idempotency: skip if loan with same customer, amount, and start_date exists
            if Loan.objects.filter(customer=customer, loan_amount=loan_amount, start_date=start_date).exists():
                continue
            # Loan ids repeat in the sheet, so the database assigns them
            loans.append(Loan(
                customer=customer,
                loan_amount=loan_amount,
                tenure=int(row['Tenure']),
                interest_rate=to_money(row['Interest Rate']),
                monthly_repayment=to_money(row['Monthly payment']),
                emis_paid_on_time=int(row['EMIs paid on Time']),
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