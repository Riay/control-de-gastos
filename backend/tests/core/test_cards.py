"""Casos tomados de estados de cuenta reales (montos verificados contra la app del banco)."""

from datetime import date
from decimal import Decimal as Dec

import pytest

from finanzas_core import (
    BankSync,
    CardTerms,
    Cycle,
    MsiPlan,
    Statement,
    Txn,
    TxnKind,
    card_status,
    estimate_minimum,
    next_cut,
    next_due,
    payoff_periods,
    quote_deferral,
)

UNO = CardTerms(
    tasa_anual=Dec("52"),
    limite=Dec("2000"),
    ciclo=Cycle.WEEKLY,
    corte_ancla=date(2026, 11, 30),
    dias_pago=6,
    minimo_pct=Dec("20"),
    cargo_atraso=Dec("39.69"),
)
UNO_EDO = Statement(
    corte=date(2026, 11, 30),
    limite_pago=date(2026, 12, 6),
    saldo=Dec("1360.53"),
    no_intereses=Dec("1360.53"),
    minimo=Dec("272.11"),
    pagado_previo=Dec("146.25"),
    intereses=Dec("13.30"),
    comisiones=Dec("39.69"),
)


class TestTarjetaSemanal:
    def test_estado_vigente_cuadra_con_el_banco(self):
        st = card_status(UNO, [], date(2026, 12, 4), statement=UNO_EDO)
        assert st.estado_vigente
        assert st.saldo == Dec("1214.28")
        assert st.para_no_intereses == Dec("1214.28")  # lo que muestra Uno
        assert st.minimo == Dec("125.86")  # 20 % de 1,360.53 − 146.25
        assert st.fecha_limite == date(2026, 12, 6)

    def test_abono_registrado_reduce_lo_que_falta(self):
        abono = Txn(date(2026, 12, 5), TxnKind.PAYMENT, Dec("125.86"))
        st = card_status(UNO, [abono], date(2026, 12, 5), statement=UNO_EDO)
        assert st.minimo == Dec("0.00")
        assert st.para_no_intereses == Dec("1088.42")

    def test_tras_el_siguiente_corte_el_estado_deja_de_ser_vigente(self):
        st = card_status(UNO, [], date(2026, 12, 7), statement=UNO_EDO)
        assert not st.estado_vigente
        assert st.minimo == Dec("242.86")  # 20 % del saldo gana a la regla Banxico

    def test_fechas_de_corte_y_pago(self):
        assert next_cut(UNO, date(2026, 12, 4)) == date(2026, 12, 7)
        assert next_cut(UNO, date(2026, 12, 7)) == date(2026, 12, 7)
        assert next_due(UNO, date(2026, 12, 4)) == date(2026, 12, 6)
        assert next_due(UNO, date(2026, 12, 6)) == date(2026, 12, 6)
        assert next_due(UNO, date(2026, 12, 9)) == date(2026, 12, 13)

    def test_aplazar_cobra_una_semana_de_intereses_y_atraso(self):
        st = card_status(UNO, [], date(2026, 12, 4), statement=UNO_EDO)
        qd = quote_deferral(UNO, st, date(2026, 12, 6), date(2026, 12, 13), st.minimo)
        assert qd.intereses == Dec("14.24")
        assert qd.comision == Dec("39.69")
        assert qd.minimo_vence_antes

    def test_plan_fijo_semanal(self):
        assert payoff_periods(UNO, Dec("1214.28"), Dec("300")) == 5


DIDI = CardTerms(tasa_anual=Dec("119"), limite=Dec("2000"), dia_pago=2)


class TestTarjetaMensual:
    def test_sin_estado_estima_intereses_con_iva(self):
        st = card_status(DIDI, [], date(2026, 12, 4), saldo_inicial=Dec("2649.52"))
        assert st.interes_mensual == Dec("304.78")
        assert not st.estado_vigente
        assert st.uso == Dec("1.3248")

    def test_aplazar_con_comision_manual(self):
        st = card_status(DIDI, [], date(2026, 12, 4), saldo_inicial=Dec("2649.52"))
        qd = quote_deferral(DIDI, st, date(2026, 12, 2), date(2026, 12, 16), Dec("344.53"), comision=Dec("464"))
        assert qd.total_costo == Dec("768.78")
        assert qd.total_a_pagar == Dec("1113.31")

    def test_pago_que_no_cubre_intereses(self):
        assert payoff_periods(DIDI, Dec("2649.52"), Dec("300")) is None

    def test_minimo_estimado_regla_banxico(self):
        terms = CardTerms(tasa_anual=Dec("60"), limite=Dec("10000"))
        # 1.5 % de 5,000 + 5,000 × 5 % × 1.16 = 75 + 290 = 365
        assert estimate_minimum(terms, Dec("5000")) == Dec("365.00")
        # Con saldo bajo gana 1.25 % del límite, topado al saldo
        assert estimate_minimum(terms, Dec("100")) == Dec("100.00")

    def test_saldo_desde_estado_con_cargos_y_abonos(self):
        terms = CardTerms(tasa_anual=Dec("60.93"), limite=Dec("20000"), dia_corte=15, dia_pago=5)
        edo = Statement(
            corte=date(2026, 11, 15),
            limite_pago=date(2026, 12, 5),
            saldo=Dec("6631.70"),
            no_intereses=Dec("6215.05"),
            minimo=Dec("846.67"),
        )
        txns = [
            Txn(date(2026, 11, 20), TxnKind.CHARGE, Dec("3152.88")),
            Txn(date(2026, 11, 28), TxnKind.PAYMENT, Dec("3500")),
            Txn(date(2026, 11, 10), TxnKind.CHARGE, Dec("999")),  # antes del corte: ya está en el saldo
        ]
        st = card_status(terms, txns, date(2026, 12, 4), statement=edo)
        assert st.saldo == Dec("6284.58")
        assert st.estado_vigente
        assert st.minimo == Dec("0.00")
        assert st.para_no_intereses == Dec("2715.05")
        assert st.cargos_desde_corte == Dec("3152.88")

    def test_estado_sigue_vigente_tras_la_fecha_limite_hasta_el_siguiente_corte(self):
        """Caso NOW Invex: corte 12 nov, límite 2 dic, pagó el mínimo el 3 dic."""
        terms = CardTerms(tasa_anual=Dec("40"), limite=Dec("25000"), dia_corte=12, dia_pago=2)
        edo = Statement(date(2026, 11, 12), date(2026, 12, 2), Dec("23343.93"), Dec("23343.93"), Dec("1800"))
        sin_pagar = card_status(terms, [], date(2026, 12, 4), statement=edo)
        assert sin_pagar.estado_vigente and sin_pagar.vencido
        assert sin_pagar.minimo == Dec("1800.00")
        pago = Txn(date(2026, 12, 3), TxnKind.PAYMENT, Dec("1800"))
        st = card_status(terms, [pago], date(2026, 12, 4), statement=edo)
        assert st.estado_vigente and not st.vencido
        assert st.minimo == Dec("0.00")
        assert st.saldo == Dec("21543.93")
        assert st.para_no_intereses == Dec("21543.93")
        assert st.abonado_estado == Dec("1800.00")
        # Al llegar el siguiente corte (12 dic) el estado deja de ser vigente
        assert not card_status(terms, [pago], date(2026, 12, 12), statement=edo).estado_vigente

    def test_pago_inmediato_sigue_vigente(self):
        terms = CardTerms(tasa_anual=Dec("60"), limite=Dec("10000"), dia_corte=15)
        edo = Statement(date(2026, 11, 15), date(2026, 11, 15), Dec("1000"), Dec("1000"), Dec("150"), inmediato=True)
        assert card_status(terms, [], date(2026, 12, 1), statement=edo).estado_vigente


class TestMsiYSincronizacion:
    def test_compra_a_meses_no_genera_intereses(self):
        terms = CardTerms(tasa_anual=Dec("60"), limite=Dec("45000"))
        txn = Txn(date(2026, 9, 9), TxnKind.CHARGE, Dec("9600"), meses=12)
        st = card_status(terms, [txn], date(2026, 12, 4))
        assert st.msi_mensual == Dec("800.00")
        assert st.msi_pendiente == Dec("7200.00")  # quedan 9 de 12
        assert st.revolvente == Dec("2400.00")

    def test_msi_del_estado_de_cuenta_avanza_con_los_cortes(self):
        terms = CardTerms(tasa_anual=Dec("60"), limite=Dec("45000"), dia_corte=15, dia_pago=5)
        edo = Statement(
            date(2026, 10, 15),
            date(2026, 11, 5),
            Dec("3000"),
            Dec("1000"),
            Dec("200"),
            msi=(MsiPlan(cuota=Dec("500"), pendiente=Dec("1500")),),
        )
        st = card_status(terms, [], date(2026, 12, 4), statement=edo)  # pasó 1 corte
        assert st.msi_pendiente == Dec("1000.00")

    def test_sincronizacion_con_banco_manda_sobre_el_estado(self):
        terms = CardTerms(tasa_anual=Dec("60"), limite=Dec("20000"), dia_corte=15, dia_pago=5)
        edo = Statement(date(2026, 11, 15), date(2026, 12, 5), Dec("5000"), Dec("5000"), Dec("500"))
        sync = BankSync(fecha=date(2026, 12, 1), saldo=Dec("5615.54"), no_intereses=Dec("4000"), minimo=Dec("300"))
        txns = [
            Txn(date(2026, 11, 20), TxnKind.CHARGE, Dec("615.54")),  # ya incluido en el saldo del banco
            Txn(date(2026, 12, 2), TxnKind.PAYMENT, Dec("300")),
        ]
        st = card_status(terms, txns, date(2026, 12, 4), statement=edo, sync=sync)
        assert st.saldo == Dec("5315.54")
        assert st.minimo == Dec("0.00")
        assert st.para_no_intereses == Dec("3700.00")


@pytest.mark.parametrize("saldo", [Dec("0"), Dec("-50")])
def test_sin_deuda_no_hay_minimo(saldo):
    st = card_status(DIDI, [], date(2026, 12, 4), saldo_inicial=saldo)
    assert st.saldo == Dec("0.00")
    assert st.minimo == Dec("0.00")


def test_fechas_mensuales_con_cambio_de_mes_y_dia_31():
    terms = CardTerms(tasa_anual=Dec("60"), dia_corte=31, dia_pago=2)
    assert next_cut(terms, date(2026, 11, 10)) == date(2026, 11, 30)  # noviembre no tiene 31
    assert next_cut(terms, date(2026, 12, 4)) == date(2026, 12, 31)
    assert next_due(terms, date(2026, 12, 4)) == date(2027, 1, 2)
    assert next_due(terms, date(2026, 12, 2)) == date(2026, 12, 2)
    assert next_cut(CardTerms(tasa_anual=Dec("1")), date(2026, 12, 4)) is None


def test_cargos_en_proceso_cuentan_como_deuda():
    terms = CardTerms(tasa_anual=Dec("60.93"), limite=Dec("20000"))
    sync = BankSync(fecha=date(2026, 12, 4), saldo=Dec("17270"), en_proceso=Dec("615.54"))
    st = card_status(terms, [], date(2026, 12, 4), sync=sync)
    assert st.saldo == Dec("17885.54")
    assert st.disponible == Dec("2114.46")  # lo que dice Banamex
