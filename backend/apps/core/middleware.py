"""Cierra la sesión de un cliente de la demo en cuanto su invitación vence o se revoca."""

from django.contrib.auth import logout

from .models import DemoInvite

SESSION_KEY = "demo_invite_id"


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
