import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load Vercel environment variables locally when using `vercel env pull`.
load_dotenv(BASE_DIR / '.env.local')

IS_VERCEL = os.environ.get('VERCEL') == '1'
IS_VERCEL_DEPLOYMENT = IS_VERCEL and os.environ.get('VERCEL_ENV') != 'development'

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if IS_VERCEL_DEPLOYMENT:
        raise ImproperlyConfigured('Set DJANGO_SECRET_KEY in the Vercel project environment.')
    SECRET_KEY = 'django-insecure-local-only-key-change-before-deployment'

DEBUG = False if IS_VERCEL_DEPLOYMENT else os.environ.get('DJANGO_DEBUG', 'True').lower() in {
    '1', 'true', 'yes',
}


def environment_list(name):
    """Read a comma-separated environment variable as a clean list."""
    return [value.strip() for value in os.environ.get(name, '').split(',') if value.strip()]


ALLOWED_HOSTS = environment_list('DJANGO_ALLOWED_HOSTS')
if IS_VERCEL:
    for variable in ('VERCEL_URL', 'VERCEL_PROJECT_PRODUCTION_URL'):
        host = os.environ.get(variable)
        if host and host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(host)
if not ALLOWED_HOSTS and not IS_VERCEL_DEPLOYMENT:
    ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
if IS_VERCEL_DEPLOYMENT and not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        'Set DJANGO_ALLOWED_HOSTS or configure a Vercel deployment URL.'
    )

CSRF_TRUSTED_ORIGINS = environment_list('DJANGO_CSRF_TRUSTED_ORIGINS')


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'portfolio',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
DATABASE_URL = os.environ.get('DATABASE_URL')
if IS_VERCEL_DEPLOYMENT and not DATABASE_URL:
    raise ImproperlyConfigured(
        'Set DATABASE_URL to a persistent PostgreSQL database in the Vercel project environment.'
    )
if DATABASE_URL:
    DATABASES['default'] = dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=0,
        ssl_require=IS_VERCEL_DEPLOYMENT,
    )


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Vercel terminates HTTPS before requests reach Django.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = 3600 if IS_VERCEL_DEPLOYMENT else 0
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'


# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
