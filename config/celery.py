import os
import django
from celery import Celery

# Set the default Django settings module
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Setup Django
django.setup()

# Create Celery app
app = Celery("fintech_payout_service")

# Load task modules from all registered Django apps
app.autodiscover_tasks()

# Configure Celery
app.config_from_object("django.conf:settings", namespace="CELERY")