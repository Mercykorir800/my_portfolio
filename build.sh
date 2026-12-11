#!/usr/bin/env bash
set -o errexit

python -m pip install -r requirements.txt
python manage.py collectstatic --noinput

if [ -z "${DATABASE_URL:-}" ]; then
  if [ -n "${POSTGRES_URL_NON_POOLING:-}" ]; then
    export DATABASE_URL="${POSTGRES_URL_NON_POOLING}"
  elif [ -n "${POSTGRES_URL:-}" ]; then
    export DATABASE_URL="${POSTGRES_URL}"
  fi
fi

if [ -n "${VERCEL:-}" ] && [ -z "${DATABASE_URL:-}" ]; then
  echo "Vercel cannot store Glomora in SQLite. Add Postgres and set DATABASE_URL, POSTGRES_URL, or POSTGRES_URL_NON_POOLING, then redeploy."
  exit 1
fi

if [ -n "${DATABASE_URL:-}" ]; then
  python manage.py migrate --noinput
fi
