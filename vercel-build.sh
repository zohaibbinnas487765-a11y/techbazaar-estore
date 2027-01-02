#!/usr/bin/env bash
# Vercel build: install deps, collect static files, and prepare the
# database (Neon PostgreSQL via DATABASE_URL env var). Build env vars
# are available here, so migrate/seed run against the real database.
set -o errexit

pip install -r requirements.txt --break-system-packages
python manage.py collectstatic --noinput

if [ -n "$DATABASE_URL" ]; then
  python manage.py migrate --noinput
  python manage.py seed_store
else
  echo "WARNING: DATABASE_URL not set - skipping migrate/seed."
  echo "Set DATABASE_URL (Neon PostgreSQL) in Vercel project env vars."
fi

# Vercel expects a non-empty output directory; copy collected static
# files into public/static so they are served by the CDN (WhiteNoise
# remains as a fallback in the Django function).
mkdir -p public/static && cp -r staticfiles/. public/static/
