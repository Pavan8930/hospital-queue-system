"""
Ensures the Celery app is loaded when Django starts, so that
shared_task-decorated functions across the project are properly
registered.
"""

from .celery import app as celery_app

__all__ = ("celery_app",)