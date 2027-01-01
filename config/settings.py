"""Django settings for TechBazaar e-store (Zohaib Bin Naseer portfolio project)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("SECRET_KEY", "django-insecure-dev-only-change-in-production")
DEBUG = os.environ.get("DEBUG", "True").lower() in ("1", "true", "yes")
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,.vercel.app,.onrender.com,.railway.app,.up.railway.app,.pythonanywhere.com").split(",") if h.strip()]

# Behind Vercel/Railway/Render HTTPS proxies: trust the forwarded proto
# and the platform domains for CSRF (login/checkout POSTs).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = [
    "https://*.vercel.app",
    "https://*.up.railway.app",
    "https://*.railway.app",
    "https://*.onrender.com",
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "store",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "store.context_processors.cart_count",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"

# SQLite by default; set DATABASE_URL for Postgres in production.
if os.environ.get("DATABASE_URL"):
    import dj_database_url
    # Neon URLs carry ?sslmode=require, which dj-database-url passes
    # through to psycopg2. On Vercel serverless keep connections short
    # (use Neon's pooled "-pooler" connection string); elsewhere reuse.
    _conn_max_age = 0 if os.environ.get("VERCEL") else 600
    DATABASES = {"default": dj_database_url.config(
        conn_max_age=_conn_max_age, conn_health_checks=True)}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Karachi"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {"staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"}}
# Serve app static files through WhiteNoise even if collectstatic output
# is not bundled (Vercel serverless); collected files still take priority.
WHITENOISE_USE_FINDERS = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"
# SEO / site identity (override SITE_URL in production for canonical links)
SITE_NAME = "TechBazaar"
SITE_URL = os.environ.get("SITE_URL", "")

# Store business rules (single source of truth for price math)
DELIVERY_FEE = 250          # PKR
FREE_DELIVERY_THRESHOLD = 5000  # PKR subtotal for free delivery
