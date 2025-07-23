import factory
from customers.models import Customer
from loans.models import Loan
from datetime import date, timedelta

class CustomerFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Customer
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    age = factory.Faker('pyint', min_value=18, max_value=70)
    phone_number = factory.Sequence(lambda n: f"99999999{n:03d}")
    monthly_salary = factory.Faker('pydecimal', left_digits=5, right_digits=2, positive=True)
    approved_limit = factory.LazyAttribute(lambda o: round(o.monthly_salary * 36 / 100000) * 100000)
    current_debt = 0

class LoanFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Loan
    customer = factory.SubFactory(CustomerFactory)
    loan_amount = factory.Faker('pydecimal', left_digits=5, right_digits=2, positive=True)
    tenure = factory.Faker('pyint', min_value=6, max_value=60)
    interest_rate = factory.Faker('pydecimal', left_digits=2, right_digits=2, positive=True, min_value=5, max_value=20)
    monthly_repayment = factory.Faker('pydecimal', left_digits=5, right_digits=2, positive=True)
    emis_paid_on_time = factory.Faker('pyint', min_value=0, max_value=12)
    start_date = factory.LazyFunction(lambda: date.today() - timedelta(days=30))
    end_date = factory.LazyFunction(lambda: date.today() + timedelta(days=335)) 