from datetime import date
from unittest.mock import patch

import pytest

from apps.finance.models import Card, Debt, Movement

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fixed_today():
    with patch("apps.finance.services.today", return_value=date(2026, 12, 4)):
        yield


@pytest.fixture
def tarjetas():
    Card.objects.create(nombre="DiDi", tipo="credito", tasa_anual=119, limite=2000, saldo_inicial=2649.52)
    Card.objects.create(nombre="Joy", tipo="credito", tasa_anual=60.93, limite=20000, saldo_inicial=6284.58)
    Card.objects.create(nombre="Sin deuda", tipo="credito", tasa_anual=50, limite=5000)
    Card.objects.create(nombre="Cancelada", tipo="credito", tasa_anual=50, limite=5000, saldo_inicial=999, activo=False)


def test_plan_con_monto_sugerido(api, tarjetas):
    r = api.get("/api/v1/plan-deudas/")
    assert r.status_code == 200
    assert [d["nombre"] for d in r.data["deudas"]] == ["DiDi", "Joy"]
    assert r.data["presupuesto"] == r.data["sugerido"]
    av, bn = r.data["resultados"]["avalancha"], r.data["resultados"]["bola_de_nieve"]
    assert av["termina"] and bn["termina"]
    assert av["orden"][0]["nombre"] == "DiDi"
    assert av["serie"][0] == "8934.10"


def test_monto_y_estrategia_explicitos(api, tarjetas):
    r = api.get("/api/v1/plan-deudas/?monto=300&estrategia=bola_de_nieve")
    assert r.data["presupuesto"] == "300" and r.data["estrategia"] == "bola_de_nieve"
    assert r.data["resultados"]["bola_de_nieve"]["termina"] is False
    assert api.get("/api/v1/plan-deudas/?monto=abc").status_code == 400
    assert api.get("/api/v1/plan-deudas/?estrategia=rapida").status_code == 400


def test_deudas_sin_fecha_con_abonos(api):
    d = Debt.objects.create(nombre="Préstamo Cris", monto=3000)
    Movement.objects.create(fecha=date(2026, 12, 1), tipo="gasto", monto=1000, deuda=d)
    Movement.objects.create(fecha=date(2026, 12, 20), tipo="gasto", monto=500, deuda=d, programado=True)
    data = api.get("/api/v1/deudas/").data[0]
    assert data["abonado"] == "1000.00" and data["falta"] == "2000.00"
