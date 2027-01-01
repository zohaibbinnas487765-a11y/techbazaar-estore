#!/usr/bin/env bash
# Vercel build: install deps, collect static files, and prepare the
# database (Neon PostgreSQL via DATABASE_URL env var). Build env vars
# are available here, so migrate/seed run against the real database.
set -o errexit

pip install --break-system-packages -r requirements.txt
python manage.py collectstatic --noinput

if [ -n "$DATABASE_URL" ]; then
  python manage.py migrate --noinput
  python manage.py seed_store
else
  echo "WARNING: DATABASE_URL not set - skipping migrate/seed."
  echo "Set DATABASE_URL (Neon PostgreSQL) in Vercel project env vars."
fi

# Vercel expects an output directory; the Django function serves
# everything (including /static/ via WhiteNoise), so keep it empty.
mkdir -p public/static && cp -r staticfiles/. public/static/
