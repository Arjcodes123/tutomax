#!/bin/sh
# Container start (S2-25): migrate, make the first Platform Admin if asked and none exists, then run ONE API process.
# One process on purpose: the per-IP limits for OTP and sign-up are counted in the process (see docs/launch-checklist.md).
set -eu
cd /app/backend

# A job (the daily commands) gives its own command: run it as it is. The web service starts with none.
if [ "$#" -gt 0 ]; then exec "$@"; fi

python -m alembic upgrade head

# Optional first Platform Admin. Both values come from the host's environment settings, never from the repository.
if [ -n "${TUTOMAX_BOOTSTRAP_ADMIN_EMAIL:-}" ] && [ -n "${TUTOMAX_PLATFORM_ADMIN_PASSWORD:-}" ]; then
  python -m app.platform.create_admin --if-none \
    --email "$TUTOMAX_BOOTSTRAP_ADMIN_EMAIL" --name "${TUTOMAX_BOOTSTRAP_ADMIN_NAME:-Platform Admin}"
fi

# Behind the host's HTTPS proxy: trust X-Forwarded-* only from the addresses in FORWARDED_ALLOW_IPS (uvicorn reads it).
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers
