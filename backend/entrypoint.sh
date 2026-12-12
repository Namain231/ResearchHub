#!/bin/sh
set -eu

python manage.py migrate --noinput

if [ "${1:-web}" = "worker" ]; then
  exec celery -A config worker --loglevel=info --concurrency=1
fi

exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 2 \
  --threads 4 \
  --timeout 300 \
  --access-logfile - \
  --error-logfile -
