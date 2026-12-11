import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse


BASE_DIR = Path(__file__).resolve().parent.parent


def _load_local_env(path):
    if "test" in sys.argv or not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_local_env(BASE_DIR / ".env")
IS_VERCEL = os.environ.get("VERCEL") == "1"


def _database_url():
    for key in ("DATABASE_URL", "POSTGRES_URL_NON_POOLING", "POSTGRES_URL"):
        value = os.environ.get(key, "").strip()
        if value:
            return value
    return ""


DATABASE_URL = _database_url()
ON_PLATFORM = IS_VERCEL or os.environ.get("RENDER") == "true"
DEBUG = os.environ.get(
    "DJANGO_DEBUG",
    "false" if (ON_PLATFORM and DATABASE_URL) else "true",
).lower() == "true"
COLLECTING_STATIC = "collectstatic" in sys.argv
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "development-only-change-me")
if not DATABASE_URL and SECRET_KEY == "development-only-change-me":
    DEBUG = True

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS",
        "localhost,127.0.0.1",
    ).split(",")
    if host.strip()
]
for platform_host in (
    os.environ.get("RENDER_EXTERNAL_HOSTNAME", ""),
    os.environ.get("VERCEL_URL", ""),
    os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", ""),
    os.environ.get("VERCEL_BRANCH_URL", ""),
):
    if platform_host and platform_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(platform_host)
if not DEBUG:
    for wildcard_host in (".vercel.app", ".onrender.com"):
        if wildcard_host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(wildcard_host)

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
if not DEBUG:
    for origin in ("https://*.vercel.app", "https://*.onrender.com"):
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)
for platform_host in (
    os.environ.get("RENDER_EXTERNAL_HOSTNAME", ""),
    os.environ.get("VERCEL_URL", ""),
    os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", ""),
    os.environ.get("VERCEL_BRANCH_URL", ""),
):
    if platform_host:
        origin = f"https://{platform_host}"
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "portfolio",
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
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]
WSGI_APPLICATION = "config.wsgi.application"

if DATABASE_URL:
    parsed_database = urlparse(DATABASE_URL)
    if parsed_database.scheme not in ("postgres", "postgresql"):
        raise ValueError(
            "DATABASE_URL must start with postgres:// or postgresql://. "
            f"The configured scheme is '{parsed_database.scheme or 'empty'}'."
        )
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": parsed_database.path.lstrip("/"),
            "USER": unquote(parsed_database.username or ""),
            "PASSWORD": unquote(parsed_database.password or ""),
            "HOST": parsed_database.hostname or "",
            "PORT": parsed_database.port or 5432,
            "OPTIONS": {"sslmode": os.environ.get("DB_SSLMODE", "prefer" if DEBUG else "require")},
            "CONN_MAX_AGE": 0 if IS_VERCEL else 60,
            "CONN_HEALTH_CHECKS": True,
        }
    }
elif IS_VERCEL and not COLLECTING_STATIC:
    # /var/task is read-only. /tmp is the only place SQLite can be created.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": "/tmp/glomora.sqlite3",
            "OPTIONS": {"timeout": 20},
        }
    }
elif (ON_PLATFORM or not DEBUG) and not COLLECTING_STATIC:
    raise ValueError(
        "Set DATABASE_URL to a PostgreSQL connection URL. "
        "SQLite cannot be used on Render."
    )
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": Path(os.environ.get("SQLITE_NAME", BASE_DIR / "db.sqlite3")),
            "OPTIONS": {"timeout": 20},
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-ke"
TIME_ZONE = "Africa/Nairobi"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG or IS_VERCEL else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
}
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = not DEBUG
SECURE_REDIRECT_EXEMPT = [r"^healthz/?$"]
SECURE_HSTS_SECONDS = 31_536_000 if not DEBUG else 0
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

MPESA = {
    "consumer_key": os.environ.get("MPESA_CONSUMER_KEY", ""),
    "consumer_secret": os.environ.get("MPESA_CONSUMER_SECRET", ""),
    "passkey": os.environ.get("MPESA_PASSKEY", ""),
    "shortcode": os.environ.get("MPESA_SHORTCODE", "174379"),
    "callback_url": os.environ.get("MPESA_CALLBACK_URL", ""),
    "base_url": os.environ.get("MPESA_BASE_URL", "https://sandbox.safaricom.co.ke").rstrip("/"),
}

BUSINESS_CONFIG = {
    "whatsapp_number": os.environ.get("BUSINESS_WHATSAPP_NUMBER", ""),
    "phone": os.environ.get("BUSINESS_PHONE", ""),
    "address": os.environ.get("BUSINESS_ADDRESS", ""),
    "maps_url": os.environ.get("BUSINESS_MAPS_URL", ""),
    "instagram_url": os.environ.get("BUSINESS_INSTAGRAM_URL", ""),
    "cancellation_notice_hours": int(os.environ.get("CANCELLATION_NOTICE_HOURS", "24")),
    "reschedule_notice_hours": int(os.environ.get("RESCHEDULE_NOTICE_HOURS", "24")),
}
