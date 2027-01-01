"""Vercel serverless entrypoint for TechBazaar (Django WSGI).

Vercel's Python runtime looks for a top-level ``app`` or ``application``
callable in ``api/index.py``. All requests are rewritten here (see
vercel.json) and Django handles routing, templates and static files
(via WhiteNoise) exactly as on a normal server.
"""
import os
import sys
from pathlib import Path

# Make the project root importable (config/, store/ live there).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
app = application
