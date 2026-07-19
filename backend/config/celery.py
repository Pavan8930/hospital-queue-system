"""
Celery application configuration.
This is the entry point Celery workers use to discover and run
tasks defined across all our Django apps (e.g. apps/appointments/tasks.py).
"""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("hospital_queue_system")

# Read Celery-related settings from Django's settings, using the
# CELERY_ prefix (e.g. CELERY_BROKER_URL becomes broker_url).
app.config_from_object("django.conf:settings", namespace="CELERY")

# Automatically discover a tasks.py file inside every app listed in
# INSTALLED_APPS, so we don't need to manually import each one here.
app.autodiscover_tasks()