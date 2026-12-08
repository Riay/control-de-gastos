"""Instancia de demostración: carga de datos ficticios, credenciales públicas y admin oculto."""

from datetime import date
from importlib import reload

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.urls import clear_url_caches
from rest_framework.test import APIClient

from apps.finance.management.commands.cargar_demo import demo_data, last_cut
from apps.finance.models import Card, Movement, Recurring, Statement

pytestmark = pytest.mark.django_db


def test_no_corre_fuera_de_la_demo(settings):
    settings.DEMO_MODE = False
    with pytest.raises(CommandError, match="DEMO_MODE"):
        call_command("cargar_demo")


def test_carga_y_restaura(settings):
    settings.DEMO_MODE = True
    call_command("cargar_demo")
    assert Card.objects.count() == 3
    assert Statement.objects.count() == 2
    assert Recurring.objects.count() == 7
    user = get_user_model().objects.get(username="demo")
    assert user.check_password("demo") and not user.is_staff

    # Lo que capture el visitante se borra en la siguiente restauración.
    Movement.objects.all().delete()
    call_command("cargar_demo", si_vacio=True)
    assert not Movement.objects.exists()
    call_command("cargar_demo")
    assert Movement.objects.exists()


def test_fechas_relativas_a_hoy():
    hoy = date(2027, 3, 3)
    cfg, months = demo_data(hoy)
    assert last_cut(hoy, 5) == date(2027, 2, 5)
    assert last_cut(hoy, 3) == hoy
    fechas = [date.fromisoformat(m["f"]) for ms in months.values() for m in ms]
    assert fechas and max(fechas) <= hoy
    # Quincena del 30 en febrero cae en el último día del mes.
    assert any(m.get("recK") == "2027-02-28" for m in months["2027-02"])
    assert cfg["cards"][1]["edos"][0]["corte"] == "2027-02-05"


def test_sesion_publica_las_credenciales(settings):
    api = APIClient()
    settings.DEMO_MODE = False
    assert "demo" not in api.get("/api/auth/session/").data
    settings.DEMO_MODE = True
    assert api.get("/api/auth/session/").data["demo"] == {"username": "demo", "password": "demo"}
    call_command("cargar_demo")
    r = api.post("/api/auth/login/", {"username": "demo", "password": "demo"}, format="json")
    assert r.data["authenticated"] and r.data["demo"]["username"] == "demo"


def test_admin_oculto_en_la_demo(settings):
    import config.urls

    def get_admin(demo: bool) -> int:
        settings.DEMO_MODE = demo
        reload(config.urls)
        clear_url_caches()
        return APIClient().get("/admin/").status_code

    try:
        assert get_admin(demo=True) == 404
    finally:
        assert get_admin(demo=False) == 302
