#!/usr/bin/env bash
set -o errexit

python -m pip install -r requirements.txt

python - <<'PY'
import os
from urllib.parse import urlparse

chosen = ""
for key in ("DATABASE_URL", "POSTGRES_URL_NON_POOLING", "POSTGRES_URL"):
    if os.environ.get(key, "").strip():
        chosen = key
        break
url = os.environ.get(chosen, "").strip() if chosen else ""
print("database variable:", chosen or "(none)")
print("database scheme:", urlparse(url).scheme or "(none)")
print("DJANGO_DEBUG:", os.environ.get("DJANGO_DEBUG", "(unset)"))
print("DJANGO_SECRET_KEY set:", bool(os.environ.get("DJANGO_SECRET_KEY", "").strip()))
PY

required_videos=(
  "static/videos/miracle-knots.mp4"
  "static/videos/goddess-braids.mp4"
)

for video in "${required_videos[@]}"; do
  if [ ! -s "$video" ]; then
    echo "Required video asset is missing or empty: $video" >&2
    exit 1
  fi
done

python manage.py collectstatic --noinput --clear

if [ -z "${DATABASE_URL:-}" ]; then
  if [ -n "${POSTGRES_URL_NON_POOLING:-}" ]; then
    export DATABASE_URL="${POSTGRES_URL_NON_POOLING}"
  elif [ -n "${POSTGRES_URL:-}" ]; then
    export DATABASE_URL="${POSTGRES_URL}"
  fi
fi

if [ -n "${DATABASE_URL:-}" ]; then
  python manage.py migrate --noinput
fi
