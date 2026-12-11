import os

from django.core.wsgi import get_wsgi_application


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()

if os.environ.get("VERCEL") == "1" and not any(
    os.environ.get(key, "").strip()
    for key in ("DATABASE_URL", "POSTGRES_URL_NON_POOLING", "POSTGRES_URL")
):
    from django.core.management import call_command

    call_command("migrate", interactive=False, verbosity=1)
