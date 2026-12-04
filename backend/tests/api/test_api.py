from datetime import date
from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

from apps.finance.models import Card, Movement

HOY = date(2026, 12, 4)
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fixed_today():
    with patch("apps.finance.services.today", return_value=HOY):
        yield


@pytest.fixture
def uno(api):
    r = api.post(
        "/api/v1/tarjetas/",
        {
            "nombre": "Uno", "tipo": "credito", "limite": "2000", "tasa_anual": "52", "ciclo": "semanal",
            "corte_ancla": "2026-11-30", "dias_pago": 6, "minimo_pct": "20", "cargo_atraso": "39.69",
        },
        format="json",
    )  # fmt: skip
    assert r.status_code == 201, r.data
    api.post(
        "/api/v1/estados/",
        {
            "tarjeta": r.data["id"], "corte": "2026-11-30", "limite_pago": "2026-12-06", "saldo": "1360.53",
            "pagado_previo": "146.25", "no_intereses": "1360.53", "minimo": "272.11", "intereses": "13.30",
            "comisiones": "39.69",
        },
        format="json",
    )  # fmt: skip
    return r.data["id"]


class TestAutenticacion:
    def test_api_requiere_sesion(self, db):
        assert APIClient().get("/api/v1/tarjetas/").status_code == 403

    def test_health_es_publico(self, db):
        r = APIClient().get("/api/health/")
        assert r.status_code == 200
        assert r.data["db"] == "ok"

    def test_login_y_logout_con_csrf(self, user):
        c = APIClient(enforce_csrf_checks=True)
        c.get("/api/auth/session/")
        token = c.cookies["csrftoken"].value
        bad = c.post("/api/auth/login/", {"username": "yair", "password": "mal"}, HTTP_X_CSRFTOKEN=token)
        assert bad.status_code == 400
        ok = c.post("/api/auth/login/", {"username": "yair", "password": "una-clave-larga-123"}, HTTP_X_CSRFTOKEN=token)
        assert ok.status_code == 200
        assert c.get("/api/v1/tarjetas/").status_code == 200
        token = c.cookies["csrftoken"].value  # Django rota el token al iniciar sesión
        assert c.post("/api/auth/logout/", HTTP_X_CSRFTOKEN=token).status_code == 204
        assert c.get("/api/v1/tarjetas/").status_code == 403


class TestTarjetas:
    def test_estado_calculado_en_el_listado(self, api, uno):
        r = api.get("/api/v1/tarjetas/")
        estado = r.data[0]["estado"]
        assert estado["para_no_intereses"] == "1214.28"
        assert estado["minimo"] == "125.86"
        assert estado["estado_vigente"] is True
        assert estado["fecha_limite"] == "2026-12-06"

    def test_pago_registrado_actualiza_el_estado(self, api, uno):
        api.post(
            "/api/v1/movimientos/",
            {"fecha": "2026-12-04", "tipo": "pago", "monto": "125.86", "destino": uno},
            format="json",
        )
        estado = api.get(f"/api/v1/tarjetas/{uno}/").data["estado"]
        assert estado["minimo"] == "0.00"
        assert estado["para_no_intereses"] == "1088.42"

    def test_tarjeta_semanal_sin_corte_es_invalida(self, api):
        r = api.post("/api/v1/tarjetas/", {"nombre": "X", "tipo": "credito", "ciclo": "semanal"}, format="json")
        assert r.status_code == 400
        assert "corte_ancla" in r.data

    def test_cotizar_aplazamiento(self, api, uno):
        r = api.get(f"/api/v1/tarjetas/{uno}/cotizar-aplazamiento/?fecha_original=2026-12-06&nueva_fecha=2026-12-13")
        assert r.status_code == 200
        assert r.data["intereses"] == "14.24"
        assert r.data["comision"] == "39.69"
        assert r.data["total_a_pagar"] == "179.79"

    def test_listado_sin_n_mas_1(self, api, uno, django_assert_max_num_queries):
        for i in range(5):
            Card.objects.create(nombre=f"T{i}", tipo="credito", tasa_anual=60, limite=1000, dia_pago=5)
        with django_assert_max_num_queries(6):
            assert len(api.get("/api/v1/tarjetas/").data) == 6


class TestMovimientosYResumen:
    def test_pago_sin_tarjeta_destino_falla(self, api):
        r = api.post("/api/v1/movimientos/", {"fecha": "2026-12-01", "tipo": "pago", "monto": "10"}, format="json")
        assert r.status_code == 400
        assert "destino" in r.data

    def test_resumen_en_base_a_efectivo(self, api, uno):
        credito = Card.objects.get(pk=uno)
        Movement.objects.create(fecha=date(2026, 12, 1), tipo="ingreso", monto=13000)
        Movement.objects.create(fecha=date(2026, 12, 2), tipo="gasto", monto=500)
        Movement.objects.create(fecha=date(2026, 12, 3), tipo="gasto", monto=800, medio=credito)
        Movement.objects.create(fecha=date(2026, 12, 4), tipo="pago", monto=125.86, destino=credito)
        Movement.objects.create(fecha=date(2026, 12, 20), tipo="gasto", monto=999)  # futuro: no cuenta
        Movement.objects.create(fecha=date(2026, 12, 3), tipo="gasto", monto=50, programado=True)
        r = api.get("/api/v1/resumen/?mes=2026-12")
        assert r.data["gastos_credito"] == "800.00"
        assert r.data["disponible"] == "12374.14"

    def test_filtro_por_mes_y_formato_invalido(self, api):
        Movement.objects.create(fecha=date(2026, 11, 30), tipo="gasto", monto=1)
        Movement.objects.create(fecha=date(2026, 12, 1), tipo="gasto", monto=2)
        assert api.get("/api/v1/movimientos/?mes=2026-12").data["count"] == 1
        assert api.get("/api/v1/movimientos/?mes=diciembre").status_code == 400


def test_capturar_el_mismo_corte_actualiza_el_estado(api, uno):
    body = {
        "tarjeta": uno, "corte": "2026-11-30", "limite_pago": "2026-12-06", "saldo": "1400.00",
        "pagado_previo": "0", "no_intereses": "1400.00", "minimo": "280.00",
    }  # fmt: skip
    r = api.post("/api/v1/estados/", body, format="json")
    assert r.status_code == 200, r.data
    assert api.get(f"/api/v1/estados/?tarjeta={uno}").data["count"] == 1
    estado = api.get(f"/api/v1/tarjetas/{uno}/").data["estado"]
    assert estado["para_no_intereses"] == "1400.00"


def test_filtrar_pagos_a_una_tarjeta_despues_del_corte(api, uno):
    for f in ("2026-11-29", "2026-12-03"):
        api.post("/api/v1/movimientos/", {"fecha": f, "tipo": "pago", "monto": "100", "destino": uno}, format="json")
    r = api.get(f"/api/v1/movimientos/?tipo=pago&destino={uno}&despues_de=2026-11-30")
    assert [m["fecha"] for m in r.data["results"]] == ["2026-12-03"]
