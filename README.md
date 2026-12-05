# Credit Approval System

## Project Overview
A production-ready Django REST API for automated credit approval, featuring robust credit scoring, loan management, background data ingestion, and a secure, scalable Dockerized deployment.

## Technology Stack
- Django 4+, Django REST Framework
- PostgreSQL 15
- Celery + Redis (background tasks)
- Docker & Docker Compose
- Pandas (Excel ingestion)
- pytest, factory_boy (testing)

## Architecture Overview
- **Apps:**
  - `customers`: Customer management
  - `loans`: Loan management
  - `core`: Shared logic, credit scoring, API, background tasks
- **Services:**
  - `web`: Django app (REST API)
  - `db`: PostgreSQL
  - `redis`: Celery broker
  - `celery`: Background worker
- **Data Flow:**
  - Excel files ingested by Celery tasks
  - API endpoints for registration, eligibility, loan creation, and queries

## Installation & Setup
### Prerequisites
- Docker & Docker Compose

### Step-by-Step Setup
1. Clone the repo and `cd` into the project directory.
2. Copy `.env.example` to `.env` and fill in secrets.
3. Place `customer_data.xlsx` and `loan_data.xlsx` in the `data/` directory.
4. Build and start all services:
   ```
   docker-compose up --build
   ```
5. Access the API at `http://localhost:8000/api/`

### Environment Variables
See `.env.example` for all required variables (DB, Redis, Django settings).

### Initial Data Loading
- Run the management command to trigger background ingestion:
  ```
  docker-compose exec web python manage.py load_data
  ```
- Monitor Celery logs for progress.

## API Documentation
### 1. Register Customer
- **POST** `/api/register`
- **Request:**
  ```json
  {
    "first_name": "John",
    "last_name": "Doe",
    "age": 30,
    "phone_number": "9999999999",
    "monthly_salary": 50000
  }
  ```
- **Response:**
  ```json
  {
    "customer_id": 1,
    "first_name": "John",
    "last_name": "Doe",
    "age": 30,
    "phone_number": "9999999999",
    "monthly_salary": 50000.0,
    "approved_limit": 1800000.0,
    "current_debt": 0.0,
    "created_at": "2024-07-22T12:00:00Z",
    "updated_at": "2024-07-22T12:00:00Z"
  }
  ```

### 2. Check Eligibility
- **POST** `/api/check-eligibility`
- **Request:**
  ```json
  {
    "customer_id": 1,
    "loan_amount": 100000,
    "interest_rate": 12.5,
    "tenure": 12
  }
  ```
- **Response:**
  ```json
  {
    "eligible": true,
    "reason": "Eligible",
    "credit_score": 78,
    "recommended_interest_rate": -1.0,
    "approval_status": "approved",
    "monthly_installment": 8900.12,
    "response_time_ms": 15
  }
  ```

### 3. Create Loan
- **POST** `/api/create-loan`
- **Request:**
  ```json
  {
    "customer_id": 1,
    "loan_amount": 100000,
    "interest_rate": 12.5,
    "tenure": 12,
    "start_date": "2024-08-01",
    "end_date": "2025-07-31"
  }
  ```
- **Response:**
  ```json
  {
    "loan_id": 1,
    "approved": true,
    "monthly_repayment": 8900.12
  }
  ```

### 4. View Loan
- **GET** `/api/view-loan/1`
- **Response:**
  ```json
  {
    "loan_id": 1,
    "customer": { john },
    "loan_amount": 100000.0,
    "tenure": 12,
    "interest_rate": 12.5,
    "monthly_repayment": 8900.12,
    "emis_paid_on_time": 0,
    "start_date": "2024-08-01",
    "end_date": "2025-07-31",
    "created_at": "2024-07-22T12:00:00Z",
    "updated_at": "2024-07-22T12:00:00Z",
    "repayments_left": 12
  }
  ```

### 5. View Customer Loans
- **GET** `/api/view-loans/1`
- **Response:**
  ```json
  [
    { "loan_id": 1, . },
    { "loan_id": 2, . }
  ]
  ```

### Error Response Example
```json
{
  "success": false,
  "error": {
    "type": "LoanEligibilityError",
    "message": "Customer is not eligible for this loan.",
    "code": 5002
  }
}
```

### Health Check
- **GET** `/api/health/`
- **Response:**
  ```json
  { "database": true, "redis": true, "status": true }
  ```

## Technical Documentation
### Database Schema
- See `models.py` in `customers` and `loans` for field types and constraints.
- **ER Diagram:**
  - Customer (1) --- (M) Loan
- **Indexes:**
  - Unique index on `phone_number` (Customer)
  - Foreign key index on `customer_id` (Loan)

### Credit Scoring Algorithm
- **Components:**
  - Past EMIs paid on time (35%)
  - Number of loans (20%)
  - Recent loan activity (20%)
  - Loan volume vs salary (15%)
  - Debt vs approved limit (10%)
- **Special Rules:**
  - If current loans > approved limit: score = 0
  - If EMIs > 50% salary: reject
- **Example:**
  - See `core/credit_scoring.py` for sample calculations and edge cases.

### Business Logic
- **Loan Approval:**
  - Uses credit score, special rules, and interest rate correction
- **Interest Rate Correction:**
  - See `core/credit_scoring.py` for mapping
- **EMI Calculation:**
  - Compound interest formula in `core/calculations.py`

## API Documentation Enhancement
- **Browsable API:** Enabled via DRF
- **OpenAPI/Swagger:** Add `drf-spectacular` or `drf-yasg` for schema generation
- **Postman Collection:** Export via DRF or manually
- **Status Codes:** 200, 201, 400, 404, 500 (see error examples)
- **API Versioning:** Add `v1/` prefix in URLs for future-proofing
- **Response Time:** Included in eligibility response

## Code Quality Standards
- All functions/classes have docstrings and type hints where appropriate
- PEP 8 compliance (use `black` and `isort`)
- Pre-commit hooks recommended
- See `.pre-commit-config.yaml` for sample config
- Code review checklist:
  - Docstrings, type hints, error handling, logging, tests, security

## Deployment & Production Checklist
- Set `DEBUG=False`, use strong `SECRET_KEY`, set `ALLOWED_HOSTS`
- Use persistent volumes for DB, static, media, and data
- Celery and logging configured for production
- Regular DB and file backups
- Monitor logs and health endpoints
- Optimize DB with indexes and connection pooling

## Troubleshooting Guide
- **Docker:** Check logs with `docker-compose logs`, ensure all services are healthy
- **DB:** Check connection settings, run migrations
- **Celery:** Check worker logs, ensure Redis is running
- **Performance:** Use `/api/health/` and log files for bottlenecks

## Development Workflow
- To add endpoints: create serializer, view, and URL
- To modify scoring: update `core/credit_scoring.py`
- For migrations: `python manage.py makemigrations && python manage.py migrate`
- For tests: `docker-compose up -d --build`, then `docker-compose exec web pytest` (coverage is reported by default)
- For contributions: follow code style, add tests, update docs

## Final Integration Verification
- Run `docker-compose up --build` and verify all services
- Use test script (see `tests/` and Postman collection)
- Confirm data persists after container restart
- Monitor logs and health endpoint

## Project Structure
- `customers/`, `loans/`, `core/`: Django apps
- `data/`: Excel files
- `logs/`: Log files
- `tests/`: Test scripts and factories
- `Dockerfile`, `docker-compose.yml`, `.env.example`: Deployment config
- `README.md`: Documentation 

---

## Contact
For any queries or support, contact:
- **Name:** Aditya Nikam
- **Email:** adityanikam9502@gmail.com 
