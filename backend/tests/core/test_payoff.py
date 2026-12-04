from decimal import Decimal as Dec

from finanzas_core import DebtInput, Strategy, minimum_total, simulate, suggested_budget

# Saldos y tasas de las tarjetas de Yair (dic 2026)
DEUDAS = [
    DebtInput("DiDi", Dec("2649.52"), Dec("119"), limite=Dec("2000")),
    DebtInput("NOW Invex", Dec("21543.93"), Dec("64.5"), limite=Dec("25000")),
    DebtInput("Joy Banamex", Dec("6284.58"), Dec("60.93"), limite=Dec("20000")),
    DebtInput("Uno", Dec("1214.28"), Dec("52"), limite=Dec("2000")),
]


def test_avalancha_paga_menos_intereses_que_bola_de_nieve():
    presupuesto = Dec("6000")
    av = simulate(DEUDAS, presupuesto, Strategy.AVALANCHE)
    bn = simulate(DEUDAS, presupuesto, Strategy.SNOWBALL)
    assert av.termina and bn.termina
    assert av.intereses < bn.intereses
    assert av.orden[0].nombre == "DiDi"  # la tasa más alta primero
    assert bn.orden[0].nombre == "Uno"  # el saldo más chico primero
    assert av.serie[0] == Dec("31692.31")
    assert av.serie[-1] == Dec("0.00")
    assert len(av.serie) == av.meses + 1


def test_presupuesto_menor_a_los_minimos_no_termina():
    r = simulate(DEUDAS, Dec("500"), Strategy.AVALANCHE)
    assert not r.termina
    assert r.falta_para_minimos


def test_presupuesto_sugerido_supera_los_minimos():
    minimos = minimum_total(DEUDAS)
    sugerido = suggested_budget(DEUDAS)
    assert sugerido > minimos
    assert sugerido % 100 == 0
    assert simulate(DEUDAS, sugerido, Strategy.AVALANCHE).termina


def test_msi_no_genera_intereses():
    con_msi = [DebtInput("Liverpool", Dec("12000"), Dec("50"), msi_pendiente=Dec("12000"), msi_mensual=Dec("1000"))]
    r = simulate(con_msi, Dec("1000"), Strategy.AVALANCHE)
    assert r.termina and r.meses == 12
    assert r.intereses == Dec("0.00")


def test_sin_deudas():
    r = simulate([], Dec("1000"), Strategy.SNOWBALL)
    assert r.termina and r.meses == 0 and r.serie == (Dec("0.00"),)
    assert suggested_budget([]) == Dec("0")
