from datetime import date
from unittest.mock import patch

import pytest

from apps.finance.models import Card, Category, Deferral, Movement, Recurring

HOY = date(2026, 12, 4)
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fixed_today():
    with patch("apps.finance.services.today", return_value=HOY):
        yield


@pytest.fixture
def datos():
    hey = Card.objects.create(nombre="Hey", tipo="debito")
    didi = Card.objects.create(
        nombre="DiDi", tipo="credito", tasa_anual=119, limite=2000, dia_pago=2, saldo_inicial=2649.52
    )
    edu = Category.objects.create(nombre="Educación")
    cole = Recurring.objects.create(
        nombre="Colegiatura", tipo="gasto", monto=2475, frecuencia="quincenal", dia=2, dia2=16,
        desde=date(2026, 9, 1), categoria=edu, medio=hey,
    )  # fmt: skip
    Recurring.objects.create(
        nombre="Nómina", tipo="ingreso", monto=13000, frecuencia="quincenal", dia=15, dia2=30, desde=date(2026, 9, 1)
    )
    return {"hey": hey, "didi": didi, "cole": cole}


def quincenas(api):
    r = api.get("/api/v1/agenda/?mes=2026-12")
    assert r.status_code == 200, r.data
    return r.data["quincenas"]


def test_agenda_por_quincena(api, datos):
    q1, q2 = quincenas(api)
    assert [o["nombre"] for o in q1["ocurrencias"]] == ["Colegiatura", "Nómina"]
    assert q1["tarjetas"][0]["nombre"] == "DiDi" and q1["tarjetas"][0]["vencido"] is True
    assert q1["queda"] == "10180.47"  # 13,000 − 2,475 − 344.53
    assert q2["arrastre"] == "10180.47"


def test_pagar_abonar_y_deshacer_una_ocurrencia(api, datos):
    url = f"/api/v1/fijos/{datos['cole'].id}/pagar/"
    r = api.post(url, {"ocurrencia": "2026-12-02", "monto": "1000"}, format="json")
    assert r.status_code == 201 and r.data["medio"] == datos["hey"].id
    occ = quincenas(api)[0]["ocurrencias"][0]
    assert occ["parcial"] and occ["falta"] == "1475.00"

    r = api.post(url, {"ocurrencia": "2026-12-02"}, format="json")  # paga lo que falta
    assert r.data["monto"] == "1475.00"
    assert quincenas(api)[0]["ocurrencias"][0]["hecho"] is True
    assert api.post(url, {"ocurrencia": "2026-12-02"}, format="json").status_code == 400

    api.delete(f"/api/v1/movimientos/{r.data['id']}/")
    assert quincenas(api)[0]["ocurrencias"][0]["falta"] == "1475.00"


def test_aplazar_omitir_y_restaurar(api, datos):
    url = f"/api/v1/fijos/{datos['cole'].id}/ajustar/"
    api.post(url, {"ocurrencia": "2026-12-02", "accion": "aplazar", "fecha": "2026-12-20"}, format="json")
    q1, q2 = quincenas(api)
    assert "Colegiatura" not in [o["nombre"] for o in q1["ocurrencias"]]
    moved = [o for o in q2["ocurrencias"] if o["aplazada"]]
    assert moved[0]["fecha"] == "2026-12-20" and moved[0]["original"] == "2026-12-02"

    api.post(url, {"ocurrencia": "2026-12-16", "accion": "omitir"}, format="json")
    assert [o["fecha"] for o in quincenas(api)[1]["ocurrencias"] if o["nombre"] == "Colegiatura"] == ["2026-12-20"]

    api.post(url, {"ocurrencia": "2026-12-02", "accion": "restaurar"}, format="json")
    assert quincenas(api)[0]["ocurrencias"][0]["fecha"] == "2026-12-02"
    assert api.post(url, {"ocurrencia": "2026-12-02", "accion": "aplazar"}, format="json").status_code == 400


def test_aplazar_tarjeta_y_cargar_costo_al_pagar(api, datos):
    didi = datos["didi"]
    r = api.put(
        f"/api/v1/tarjetas/{didi.id}/aplazamiento/",
        {"fecha_original": "2026-12-02", "nueva_fecha": "2026-12-16", "intereses": "304.78", "comision": "464"},
        format="json",
    )
    assert r.status_code == 200
    q1, q2 = quincenas(api)
    assert q1["tarjetas"] == []
    assert q2["tarjetas"][0]["falta"] == "1113.31"

    api.post(
        "/api/v1/movimientos/",
        {"fecha": "2026-12-04", "tipo": "pago", "monto": "1113.31", "destino": didi.id, "medio": datos["hey"].id},
        format="json",
    )
    costo = Movement.objects.get(nota="Costo estimado por aplazar pago")
    assert costo.medio == didi and str(costo.monto) == "768.78"
    assert Deferral.objects.get(tarjeta=didi).cargado
    # Un segundo pago no vuelve a cargar el costo
    uno_peso = {"fecha": "2026-12-04", "tipo": "pago", "monto": "1", "destino": didi.id}
    api.post("/api/v1/movimientos/", uno_peso, format="json")
    assert Movement.objects.filter(nota="Costo estimado por aplazar pago").count() == 1
    estado = api.get(f"/api/v1/tarjetas/{didi.id}/").data["estado"]
    assert estado["saldo"] == "2303.99"  # 2,649.52 + 768.78 − 1,113.31 − 1

    assert api.delete(f"/api/v1/tarjetas/{didi.id}/aplazamiento/").status_code == 204


def test_aplazamiento_invalido(api, datos):
    r = api.put(
        f"/api/v1/tarjetas/{datos['didi'].id}/aplazamiento/",
        {"fecha_original": "2026-12-02", "nueva_fecha": "2026-12-01"},
        format="json",
    )
    assert r.status_code == 400


def test_agenda_sin_n_mas_1(api, datos, django_assert_max_num_queries):
    for i in range(6):
        Card.objects.create(nombre=f"T{i}", tipo="credito", tasa_anual=60, limite=1000, dia_pago=10, saldo_inicial=500)
        Recurring.objects.create(nombre=f"F{i}", tipo="gasto", monto=100, frecuencia="mensual", dia=5)
    with django_assert_max_num_queries(10):
        quincenas(api)
