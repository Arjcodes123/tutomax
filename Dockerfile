# Tutomax: one image holds the API and the built pages (S2-25). Build:  docker build -t tutomax .
# Run it with the settings in .env.example (see docs/launch-checklist.md). No secret is baked into the image.

# ---- 1. build the pages ----
FROM node:24-slim AS pages
WORKDIR /build
COPY app/frontend/package.json app/frontend/package-lock.json ./
RUN npm ci
COPY app/frontend/ ./
RUN npm run build

# ---- 2. the API, serving the pages ----
FROM python:3.13-slim AS app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY app/backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt
COPY app/backend/ backend/
COPY scripts/docker-entrypoint.sh /entrypoint.sh
COPY --from=pages /build/dist /app/pages
RUN sed -i 's/\r$//' /entrypoint.sh && chmod +x /entrypoint.sh \
    && useradd --system --uid 10001 tutomax && chown -R tutomax /app
USER tutomax
ENV TUTOMAX_ENV=production TUTOMAX_STATIC_DIR=/app/pages TUTOMAX_OUTBOX_DIR=/tmp/outbox PORT=8000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s \
  CMD python -c "import os,urllib.request as u; u.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\",\"8000\")}/api/health', timeout=4)"
ENTRYPOINT ["/entrypoint.sh"]
