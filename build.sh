#!/usr/bin/env bash
set -o errexit

python -m pip install -r requirements.txt
python manage.py collectstatic --noinput

if [ -n "${DATABASE_URL:-}" ]; then
  python manage.py migrate --noinput
fi
