
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --requirement requirements.txt \
    && groupadd --gid 10001 agriconnect \
    && useradd --uid 10001 --gid agriconnect --no-create-home --shell /usr/sbin/nologin agriconnect

COPY --chown=10001:10001 app.py .
COPY --chown=10001:10001 templates ./templates
COPY --chown=10001:10001 static ./static

USER 10001:10001

FROM base AS test
COPY --chown=10001:10001 tests ./tests
CMD ["sh", "-c", "AGRI_API_KEY=test-only-key AGRI_SESSION_SECRET=test-session-secret exec python -m unittest discover -s tests -v"]

FROM base AS runtime

ENV PORT=8080 \
    APP_ENV=production \
    AGRI_DATABASE_PATH=/data/agriconnect.sqlite3

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '8080') + '/health', timeout=2)"]

CMD ["sh", "-c", "exec gunicorn --workers 1 --bind 0.0.0.0:${PORT} --access-logfile - --error-logfile - app:app"]
