"""WSGI config for EBABIL FORCE."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ebabil_force.settings")

application = get_wsgi_application()
