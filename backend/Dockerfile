# ---- Base image ----
FROM python:3.14-slim AS base

# Prevents Python from writing .pyc files and buffering stdout/stderr,
# which makes container logs appear immediately rather than being
# buffered and delayed.
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System dependencies needed to build psycopg and Pillow from source
# if a prebuilt wheel isn't available for this exact base image.
# System dependencies: libpq-dev/gcc for building psycopg/Pillow from
# source if needed, netcat-openbsd for entrypoint.sh's Postgres
# readiness check.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# ---- Dependencies ----
# Copying only requirements first (before the rest of the code) lets
# Docker cache this layer — as long as requirements don't change,
# rebuilding the image after a code change skips reinstalling every
# package, dramatically speeding up iterative builds.
COPY requirements/ /app/requirements/
RUN pip install --no-cache-dir -r requirements/prod.txt

# ---- Application code ----
COPY backend/ /app/

# Collects all static files (admin CSS/JS, drf-spectacular's Swagger
# UI assets) into a single directory Nginx will serve directly,
# rather than routing static file requests through Django itself.
RUN python manage.py collectstatic --noinput --settings=config.settings.production || true

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]