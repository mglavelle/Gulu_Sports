#!/bin/sh
set -e

python manage.py migrate --noinput
python manage.py ensure_admin

# ESPN score/odds sync runs alongside the web server and restarts if it ever dies.
(
  while true; do
    python manage.py run_scheduler || echo "scheduler exited; restarting in 30s"
    sleep 30
  done
) &

exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_WORKERS:-2}" \
  --threads 4 \
  --timeout 120 \
  --forwarded-allow-ips "*" \
  --access-logfile - \
  --error-logfile -
