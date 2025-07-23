#!/bin/sh
set -e

# Wait for DB
until nc -z "$DJANGO_DB_HOST" "$DJANGO_DB_PORT"; do
  echo "Waiting for database..."
  sleep 2
done

# Run migrations
python manage.py migrate --noinput

# Only run collectstatic if not a celery worker
if [ "$CELERY_WORKER" != "1" ]; then
  python manage.py collectstatic --noinput
fi

# Optionally load initial data (uncomment if needed)
# python manage.py loaddata initial_data.json

exec "$@" 