# syntax=docker/dockerfile:1.7
FROM python:3.15-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

FROM base AS deps
COPY requirements.txt ./
RUN pip install --prefix=/install -r requirements.txt

FROM base AS runtime
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} DJANGO_SETTINGS_MODULE=config.settings.prod
COPY --from=deps /install /usr/local
RUN useradd --system --uid 10001 --home /app app
COPY --chown=app:app . .
RUN DJANGO_SECRET_KEY=build-only-collectstatic-0000000000000000000000 python manage.py collectstatic --noinput
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health/', timeout=4).status==200 else 1)"
ENTRYPOINT ["sh", "./docker-entrypoint.sh"]
# --no-control-socket: gunicorn 25+ intenta crear un socket de control que no usamos (y falla sin permisos).
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-", "--no-control-socket"]
