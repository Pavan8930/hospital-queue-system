#!/bin/bash
set -e

echo "Waiting for PostgreSQL to be ready..."
while ! nc -z "$DB_HOST" "$DB_PORT"; do
  sleep 0.5
done
echo "PostgreSQL is ready."

echo "Running migrations..."
python manage.py migrate --noinput

if [ "$#" -eq 0 ]; then
  echo "No command provided — starting Daphne server (default)..."
  exec daphne -b 0.0.0.0 -p 8000 config.asgi:application
else
  echo "Starting provided command: $@"
  exec "$@"
fi