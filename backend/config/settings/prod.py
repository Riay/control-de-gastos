import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import SECRET_KEY

if len(SECRET_KEY) < 40:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY debe tener al menos 40 caracteres en producción.")

# TLS termina en Cloudflare Tunnel / proxy; Nginx reenvía X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Cookies solo por HTTPS. Únicamente el modo "solo esta PC" (http://localhost) lo apaga:
# ahí el tráfico nunca sale de la máquina. Ver docs/operations/instalacion-windows.md.
SECURE_COOKIES = os.environ.get("DJANGO_SECURE_COOKIES", "true").lower() != "false"
SESSION_COOKIE_SECURE = SECURE_COOKIES
CSRF_COOKIE_SECURE = SECURE_COOKIES
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
