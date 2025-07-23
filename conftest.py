import pytest
from django.conf import settings

@pytest.fixture(scope='session')
def django_db_setup():
    settings.DATABASES['default'] = {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'test_creditdb',
        'USER': 'credituser',
        'PASSWORD': 'creditpass',
        'HOST': 'localhost',
        'PORT': '5432',
    } 