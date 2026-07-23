#!/bin/bash
set -e

echo "Waiting for PostgreSQL to be ready..."
if [ -n "$DB_HOST" ]; then
  while ! nc -z "$DB_HOST" "$DB_PORT"; do
    sleep 0.5
  done
  echo "PostgreSQL is ready."
fi

echo "Running migrations..."
python manage.py migrate --noinput

echo "Creating default superuser (if configured)..."
python manage.py create_default_superuser

echo "Collecting static files..."
python manage.py collectstatic --noinput

if [ "$#" -eq 0 ]; then
  PORT="${PORT:-8000}"
  echo "No command provided — starting Daphne server on port $PORT..."
  exec daphne -b 0.0.0.0 -p "$PORT" config.asgi:application
else
  echo "Starting provided command: $@"
  exec "$@"
fi