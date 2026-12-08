"""Salud del servicio y autenticación por sesión (un solo usuario, ver ADR-0003)."""

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db import connection
from django.db.models import F
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .middleware import ACCESS_EMAIL_KEY, SESSION_KEY
from .models import DemoInvite


class LoginThrottle(AnonRateThrottle):
    """Limita intentos de inicio de sesión por IP."""

    scope = "login"


@api_view(["GET"])
@permission_classes([AllowAny])
def health(_request: Request) -> Response:
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT 1")
        db = "ok"
    except Exception:  # pragma: no cover - solo si la BD cae
        db = "error"
    code = status.HTTP_200_OK if db == "ok" else status.HTTP_503_SERVICE_UNAVAILABLE
    return Response({"status": "ok" if db == "ok" else "degraded", "db": db, "version": settings.APP_VERSION}, code)


def session_data(request: Request) -> dict:
    user = request.user
    data = {"authenticated": user.is_authenticated, "username": user.get_username() or None}
    if settings.DEMO_MODE:
        invite = DemoInvite.objects.filter(pk=request.session.get(SESSION_KEY)).only("expira").first()
        if invite:
            expira = invite.expira
        elif user.is_authenticated and request.session.get(ACCESS_EMAIL_KEY):
            expira = request.session.get_expiry_date()
        else:
            expira = None
        data["demo"] = {"expira": expira.isoformat() if expira else None}
    return data


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def session(request: Request) -> Response:
    """Entrega la cookie CSRF y dice si hay sesión activa."""
    return Response(session_data(request))


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login_view(request: Request) -> Response:
    user = authenticate(
        request,
        username=str(request.data.get("username", "")),
        password=str(request.data.get("password", "")),
    )
    if user is None:
        return Response({"detail": "Usuario o contraseña incorrectos."}, status=status.HTTP_400_BAD_REQUEST)
    login(request, user)
    return Response(session_data(request))


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def invite_login(request: Request) -> Response:
    """Entra a la demo con una liga de invitación. La sesión dura lo mismo que la invitación."""
    if not settings.DEMO_MODE:
        return Response(status=status.HTTP_404_NOT_FOUND)
    invite = DemoInvite.find_valid(str(request.data.get("token", "")))
    user = get_user_model().objects.filter(username=settings.DEMO_USERNAME, is_active=True).first()
    if invite is None or user is None:
        return Response(
            {"detail": "La invitación no es válida o ya venció. Pide una liga nueva."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    request.session[SESSION_KEY] = invite.pk
    request.session.set_expiry(invite.expira)
    DemoInvite.objects.filter(pk=invite.pk).update(usos=F("usos") + 1, ultimo_acceso=timezone.now())
    return Response(session_data(request))


@api_view(["POST"])
def logout_view(request: Request) -> Response:
    logout(request)
    return Response(status=status.HTTP_204_NO_CONTENT)
