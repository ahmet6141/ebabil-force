"""Celery configuration for EBABIL FORCE."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ebabil_force.settings")

app = Celery("ebabil_force")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
