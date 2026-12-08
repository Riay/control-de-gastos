"""Sesiones de la demo.

- DemoInviteMiddleware: cierra la sesión de un invitado en cuanto su liga vence o se revoca.
- DemoAccessMiddleware: si Cloudflare Access ya verificó el correo (código por email), entra directo
  como usuario demo por DEMO_SESSION_MINUTES. Solo en DEMO_MODE.

Confiar en el encabezado de Access es seguro aquí porque web-demo no publica puertos: la única
entrada es el túnel, y Cloudflare elimina ese encabezado si viene del cliente. Sin Access delante,
el encabezado no llega y la demo vuelve a pedir liga de invitación.
"""

import logging

from django.conf import settings
from django.contrib.auth import get_user_model, login, logout

from .models import DemoInvite

SESSION_KEY = "demo_invite_id"
ACCESS_EMAIL_KEY = "demo_access_email"
ACCESS_HEADER = "HTTP_CF_ACCESS_AUTHENTICATED_USER_EMAIL"

log = logging.getLogger("demo")


class DemoInviteMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        invite_id = request.session.get(SESSION_KEY)
        if invite_id is not None:
            invite = DemoInvite.objects.filter(pk=invite_id).only("expira", "revocada").first()
            if invite is None or not invite.vigente:
                logout(request)
        return self.get_response(request)


class DemoAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        email = request.META.get(ACCESS_HEADER, "").strip().lower()
        if settings.DEMO_MODE and email and not request.user.is_authenticated:
            user = get_user_model().objects.filter(username=settings.DEMO_USERNAME, is_active=True).first()
            if user is not None:
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                request.session[ACCESS_EMAIL_KEY] = email[:254]
                request.session.set_expiry(settings.DEMO_SESSION_MINUTES * 60)
                log.info("Acceso a la demo: %s", email)
        return self.get_response(request)
