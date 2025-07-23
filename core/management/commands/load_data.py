import logging
from django.core.management.base import BaseCommand
from core.tasks import ingest_customer_data, ingest_loan_data

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Trigger background ingestion of customer and loan data from Excel files.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('Starting data ingestion...'))
        try:
            customer_result = ingest_customer_data.delay()
            loan_result = ingest_loan_data.delay()
            self.stdout.write(self.style.SUCCESS('Customer ingestion task triggered.'))
            self.stdout.write(self.style.SUCCESS('Loan ingestion task triggered.'))
            self.stdout.write('Monitor Celery logs for progress and errors.')
        except Exception as e:
            logger.error(f'Error triggering ingestion tasks: {e}')
            self.stdout.write(self.style.ERROR(f'Error: {e}')) 