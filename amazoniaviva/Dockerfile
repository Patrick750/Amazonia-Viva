FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --system appuser \
    && useradd --system --gid appuser --no-create-home appuser \
    && mkdir -p /app/staticfiles \
    && chown -R appuser:appuser /app

COPY --chown=appuser:appuser . .

USER appuser

RUN SECRET_KEY=collectstatic-build-only-placeholder-key-0123456789abcdef \
    python manage.py collectstatic --noinput

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; host = next((('health.' + h.lstrip('.')) if h.startswith('.') else h for h in (x.strip() for x in os.environ.get('ALLOWED_HOSTS', '127.0.0.1').split(',')) if h and h != '*'), '127.0.0.1'); req = urllib.request.Request('http://127.0.0.1:8000/admin/login/', headers={'Host': host, 'X-Forwarded-Proto': 'https'}); resp = urllib.request.urlopen(req, timeout=3); assert resp.status == 200" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "--max-requests", "1000", "--max-requests-jitter", "100", "--access-logfile", "-", "--error-logfile", "-", "amazoniaviva.wsgi:application"]