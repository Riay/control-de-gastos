"""Ligas de invitación a la demo: entran sin contraseña y la sesión muere al vencer o revocarse."""

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import DemoInvite, hash_token

pytestmark = pytest.mark.django_db


@pytest.fixture
def demo(settings):
    settings.DEMO_MODE = True
    settings.DEMO_PASSWORD = ""
    settings.CSRF_TRUSTED_ORIGINS = ["https://demo.ejemplo.mx"]
    call_command("cargar_demo", stdout=StringIO())


def invitar(*args: str) -> str:
    out = StringIO()
    call_command("invitar_demo", *args, stdout=out)
    return out.getvalue()


def token_de(salida: str) -> str:
    return salida.strip().splitlines()[-1].rsplit("/", 1)[-1]


def test_liga_entra_y_publica_vencimiento(demo):
    salida = invitar("Cliente X", "--horas", "24")
    assert "https://demo.ejemplo.mx/invitacion/" in salida
    token = token_de(salida)
    invite = DemoInvite.objects.get()
    assert invite.token_hash == hash_token(token) and token not in invite.token_hash

    api = APIClient()
    r = api.post("/api/auth/invitacion/", {"token": token}, format="json")
    assert r.status_code == 200 and r.data["authenticated"] and r.data["demo"]["expira"]
    assert api.get("/api/v1/tarjetas/").status_code == 200
    invite.refresh_from_db()
    assert invite.usos == 1 and invite.ultimo_acceso


def test_sesion_se_cierra_al_vencer_o_revocar(demo):
    api = APIClient()
    api.post("/api/auth/invitacion/", {"token": token_de(invitar("A", "--minutos", "30"))}, format="json")
    invite = DemoInvite.objects.get()
    invitar("--revocar", str(invite.pk))
    assert api.get("/api/v1/tarjetas/").status_code == 403

    api = APIClient()
    api.post("/api/auth/invitacion/", {"token": token_de(invitar("B", "--minutos", "30"))}, format="json")
    DemoInvite.objects.filter(nombre="B").update(expira=timezone.now() - timedelta(seconds=1))
    assert api.get("/api/v1/tarjetas/").status_code == 403


def test_liga_vencida_o_falsa(demo):
    token = token_de(invitar("C", "--minutos", "5"))
    DemoInvite.objects.update(expira=timezone.now() - timedelta(minutes=1))
    for t in (token, "inventado"):
        r = APIClient().post("/api/auth/invitacion/", {"token": t}, format="json")
        assert r.status_code == 400


def test_listar_y_validaciones(demo, settings):
    assert "No hay invitaciones" in invitar("--listar")
    invitar("Cliente X", "--horas", "2")
    assert "vigente" in invitar("--listar")
    with pytest.raises(CommandError, match="duración"):
        invitar("Corto", "--minutos", "1")
    with pytest.raises(CommandError, match="nombre"):
        invitar("--horas", "1")
    with pytest.raises(CommandError, match="No existe"):
        invitar("--revocar", "999")
    settings.DEMO_MODE = False
    with pytest.raises(CommandError, match="DEMO_MODE"):
        invitar("X", "--horas", "1")
    assert APIClient().post("/api/auth/invitacion/", {"token": "x"}, format="json").status_code == 404
