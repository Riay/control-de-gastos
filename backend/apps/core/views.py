"""Salud del servicio y autenticación por sesión (un solo usuario, ver ADR-0003)."""

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.db import connection
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle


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


def session_data(user) -> dict:
    data = {"authenticated": user.is_authenticated, "username": user.get_username() or None}
    if settings.DEMO_MODE:
        # Las credenciales de la demo son públicas a propósito: se muestran en la pantalla de acceso.
        data["demo"] = {"username": settings.DEMO_USERNAME, "password": settings.DEMO_PASSWORD}
    return data


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def session(request: Request) -> Response:
    """Entrega la cookie CSRF y dice si hay sesión activa."""
    return Response(session_data(request.user))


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
    return Response(session_data(user))


@api_view(["POST"])
def logout_view(request: Request) -> Response:
    logout(request)
    return Response(status=status.HTTP_204_NO_CONTENT)
