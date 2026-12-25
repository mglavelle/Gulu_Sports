FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATA_DIR=/data \
    PORT=8000

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
# collectstatic needs a key at build time only; the real one comes from the environment at runtime.
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput
RUN chmod +x docker/entrypoint.sh \
    && mkdir -p /data \
    && chown -R 99:100 /data /app

# Unraid's default nobody:users
USER 99:100
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=5s --start-period=30s \
  CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/healthz',timeout=4)" || exit 1
ENTRYPOINT ["docker/entrypoint.sh"]
