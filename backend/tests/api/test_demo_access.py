"""Entrada a la demo con el código de Cloudflare Access: sin usuario ni contraseña, 30 minutos."""

from io import StringIO

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

HEADER = {"HTTP_CF_ACCESS_AUTHENTICATED_USER_EMAIL": "Visitante@Ejemplo.com"}


@pytest.fixture
def demo(settings):
    settings.DEMO_MODE = True
    settings.DEMO_PASSWORD = ""
    call_command("cargar_demo", stdout=StringIO())


def test_access_entra_directo_por_30_minutos(demo, caplog):
    api = APIClient()
    caplog.set_level("INFO", logger="demo")
    r = api.get("/api/auth/session/", **HEADER)
    assert r.data["authenticated"] and r.data["username"] == "demo"
    assert r.data["demo"]["expira"]
    assert api.session.get_expiry_age() == 30 * 60
    assert api.session["demo_access_email"] == "visitante@ejemplo.com"
    assert "visitante@ejemplo.com" in caplog.text
    assert api.get("/api/v1/tarjetas/").status_code == 200


def test_sin_encabezado_pide_invitacion(demo):
    r = APIClient().get("/api/auth/session/")
    assert not r.data["authenticated"] and r.data["demo"] == {"expira": None}


def test_fuera_de_la_demo_se_ignora(settings):
    settings.DEMO_MODE = False
    r = APIClient().get("/api/auth/session/", **HEADER)
    assert not r.data["authenticated"]
