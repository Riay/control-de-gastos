import json

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.finance.models import Card, Movement, Recurring, Statement

RESPALDO = {
    "cfg": {
        "cats": ["Súper", "Comida"],
        "catsIng": ["Sueldo"],
        "presu": {"Súper": 4000},
        "cards": [
            {
                "id": "c1", "nombre": "Uno", "tipo": "credito", "limite": 2000, "tasa": 52, "ciclo": "semanal",
                "corteF": "2026-11-30", "diasPago": 6, "minPct": 20, "comAtraso": 39.69, "corte": 30, "pago": 6,
                "edos": [{
                    "corte": "2026-11-30", "limite": "2026-12-06", "saldo": 1360.53, "pag": 146.25,
                    "noInt": 1360.53, "min": 272.11, "int": 13.3, "com": 39.69, "msi": [],
                }],
                "plan": {"modo": "fijo", "monto": 300},
            },
            {"id": "c2", "nombre": "Hey débito", "tipo": "debito"},
        ],
        "rec": [{
            "id": "r1", "nombre": "Colegiatura", "tipo": "gasto", "monto": 2475, "frec": "quincenal",
            "dia": 2, "dia2": 16, "cat": "Educación", "medio": "c2", "activo": "si",
            "aj": {"2026-12-16": {"f": "2026-12-20"}},
        }],
        "deudas": [{"id": "d1", "nombre": "Préstamo Cris", "tipo": "debo", "monto": 3000}],
        "metas": [{"id": "m1", "nombre": "España 2027", "monto": 170000, "fecha": "2027-12-01", "inicial": 0}],
    },
    "months": {
        "2026-12": [
            {"id": "a", "f": "2026-12-01", "t": "ingreso", "monto": 13000, "cat": "Sueldo", "medio": "c2"},
            {"id": "b", "f": "2026-12-02", "t": "gasto", "monto": 2475, "cat": "Educación", "medio": "c2",
             "rec": "r1", "recK": "2026-12-02"},
            {"id": "c", "f": "2026-12-03", "t": "gasto", "monto": 420, "cat": "Comida", "medio": "efectivo"},
            {"id": "d", "f": "2026-12-04", "t": "pago", "monto": 125.86, "medio": "c2", "dest": "c1"},
            {"id": "e", "f": "2026-12-04", "t": "pago", "monto": 10, "dest": "borrada"},
            {"id": "f", "f": "2026-12-15", "t": "gasto", "monto": 900, "cat": "Casa", "pend": True},
        ]
    },
}  # fmt: skip

pytestmark = pytest.mark.django_db


@pytest.fixture
def archivo(tmp_path):
    p = tmp_path / "respaldo.json"
    p.write_text(json.dumps(RESPALDO), encoding="utf-8")
    return p


def test_importa_todo(archivo):
    call_command("importar_respaldo", str(archivo))
    uno = Card.objects.get(nombre="Uno")
    assert uno.ciclo == "semanal" and uno.dias_pago == 6 and uno.plan_modo == "fijo"
    assert Statement.objects.get(tarjeta=uno).pagado_previo == pytest.approx(146.25)
    assert Recurring.objects.get().ajustes == {"2026-12-16": {"f": "2026-12-20"}}
    assert Movement.objects.count() == 5  # el pago a una tarjeta borrada se omite
    assert Movement.objects.get(legacy_id="c").medio is None  # efectivo
    assert Movement.objects.get(legacy_id="f").programado
    assert Movement.objects.get(legacy_id="b").recurrente.nombre == "Colegiatura"


def test_no_duplica_sin_reemplazar(archivo):
    call_command("importar_respaldo", str(archivo))
    with pytest.raises(CommandError):
        call_command("importar_respaldo", str(archivo))
    call_command("importar_respaldo", str(archivo), "--reemplazar")
    assert Card.objects.count() == 2


def test_simular_no_guarda(archivo):
    call_command("importar_respaldo", str(archivo), "--simular")
    assert Card.objects.count() == 0
