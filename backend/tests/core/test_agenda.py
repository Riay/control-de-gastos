"""Agenda: mismos casos que se validaron en la versión 0 con los datos de Yair."""

from datetime import date
from decimal import Decimal as Dec

from finanzas_core import (
    Adjustment,
    CardTerms,
    Cycle,
    DeferralInfo,
    Frequency,
    LinkedPayment,
    PaymentPlan,
    PlainMovement,
    RecurringDef,
    Schedule,
    Statement,
    card_payments,
    card_status,
    fortnights,
    month_occurrences,
)

HOY = date(2026, 12, 4)

UNO = CardTerms(
    tasa_anual=Dec("52"), limite=Dec("2000"), ciclo=Cycle.WEEKLY, corte_ancla=date(2026, 11, 30), dias_pago=6,
    minimo_pct=Dec("20"), cargo_atraso=Dec("39.69"),
)  # fmt: skip
UNO_EDO = Statement(
    corte=date(2026, 11, 30), limite_pago=date(2026, 12, 6), saldo=Dec("1360.53"), no_intereses=Dec("1360.53"),
    minimo=Dec("272.11"), pagado_previo=Dec("146.25"),
)  # fmt: skip
DIDI = CardTerms(tasa_anual=Dec("119"), limite=Dec("2000"), dia_pago=2)


def uno_payments(plan=None, month=12):
    plan = plan or PaymentPlan()
    st = card_status(UNO, [], HOY, statement=UNO_EDO)
    return card_payments(1, "Uno", UNO, plan, st, [], 2026, month, HOY)


class TestPagosDeTarjeta:
    def test_semanal_estado_real_y_siguiente_estimado(self):
        items = uno_payments()
        assert [(i.fecha, i.falta, i.real) for i in items] == [
            (date(2026, 12, 6), Dec("125.86"), True),
            (date(2026, 12, 13), Dec("217.68"), False),  # 20 % de lo que queda tras pagar el mínimo
        ]

    def test_semanal_plan_fijo_agenda_cada_semana_hasta_liquidar(self):
        plan = PaymentPlan("fijo", Dec("300"))
        dic = uno_payments(plan)
        assert [(i.fecha.day, i.falta) for i in dic] == [
            (6, Dec("300.00")), (13, Dec("300.00")), (20, Dec("300.00")), (27, Dec("300.00")),
        ]  # fmt: skip
        st = card_status(UNO, [], HOY, statement=UNO_EDO)
        jan = card_payments(1, "Uno", UNO, plan, st, [], 2027, 1, HOY)
        assert [(i.fecha, i.falta) for i in jan] == [(date(2027, 1, 3), Dec("14.28"))]

    def test_plan_cubierto_deja_el_resto_como_opcional(self):
        from finanzas_core import Txn, TxnKind

        st = card_status(UNO, [Txn(date(2026, 12, 4), TxnKind.PAYMENT, Dec("125.86"))], HOY, statement=UNO_EDO)
        it = card_payments(1, "Uno", UNO, PaymentPlan(), st, [], 2026, 12, HOY)[0]
        assert it.hecho and it.falta == Dec("0.00") and it.opcional == Dec("1088.42")

    def test_mensual_vencido_y_aplazado(self):
        st = card_status(DIDI, [], HOY, saldo_inicial=Dec("2649.52"))
        items = card_payments(2, "DiDi", DIDI, PaymentPlan(), st, [], 2026, 12, HOY)
        assert len(items) == 1 and items[0].vencido and items[0].falta == Dec("344.53")
        ap = DeferralInfo(date(2026, 12, 2), date(2026, 12, 16), intereses=Dec("304.78"), comision=Dec("464"))
        items = card_payments(2, "DiDi", DIDI, PaymentPlan(), st, [], 2026, 12, HOY, deferral=ap)
        it = items[0]
        assert it.fecha == date(2026, 12, 16) and it.aplazado_de == date(2026, 12, 2)
        assert it.falta == Dec("1113.31") and not it.vencido

    def test_aplazar_a_otro_mes_saca_el_pago_de_este(self):
        st = card_status(DIDI, [], HOY, saldo_inicial=Dec("2649.52"))
        ap = DeferralInfo(clave=date(2026, 12, 2), nueva_fecha=date(2027, 1, 5))
        assert card_payments(2, "DiDi", DIDI, PaymentPlan(), st, [], 2026, 12, HOY, deferral=ap) == []
        jan = card_payments(2, "DiDi", DIDI, PaymentPlan(), st, [], 2027, 1, HOY, deferral=ap)
        assert [i.fecha for i in jan] == [date(2027, 1, 2), date(2027, 1, 5)]  # el de enero y el aplazado

    def test_pago_registrado_marca_hecho(self):
        st = card_status(DIDI, [], HOY, saldo_inicial=Dec("2305"))
        items = card_payments(2, "DiDi", DIDI, PaymentPlan(), st, [(date(2026, 12, 1), Dec("344.53"))], 2026, 12, HOY)
        assert items[0].hecho and items[0].pagado == Dec("344.53")

    def test_meses_pasados_no_muestran_pagos(self):
        st = card_status(DIDI, [], HOY, saldo_inicial=Dec("1000"))
        assert card_payments(2, "DiDi", DIDI, PaymentPlan(), st, [], 2026, 11, HOY) == []


COLE = RecurringDef(
    id=1, nombre="Colegiatura", tipo="gasto", monto=Dec("2475"),
    schedule=Schedule(Frequency.SEMIMONTHLY, dia=2, dia2=16, desde=date(2026, 9, 1)),
)  # fmt: skip
NOMINA = RecurringDef(
    id=2, nombre="Nómina", tipo="ingreso", monto=Dec("13000"),
    schedule=Schedule(Frequency.SEMIMONTHLY, dia=15, dia2=30, desde=date(2026, 9, 1)),
)  # fmt: skip
STARTV = RecurringDef(
    id=3, nombre="Star TV", tipo="gasto", monto=Dec("300"),
    schedule=Schedule(Frequency.MONTHLY, dia=10, desde=date(2026, 9, 1)), con_credito=True,
)  # fmt: skip


class TestOcurrencias:
    def test_abono_parcial(self):
        links = {(1, date(2026, 12, 2)): [LinkedPayment(10, date(2026, 12, 2), Dec("1000"))]}
        occ = month_occurrences([COLE], links, 2026, 12)
        assert [(o.fecha.day, o.pagado, o.falta, o.parcial) for o in occ] == [
            (2, Dec("1000.00"), Dec("1475.00"), True),
            (16, Dec("0.00"), Dec("2475.00"), False),
        ]

    def test_aplazar_omitir_y_cambiar_monto(self):
        cole = RecurringDef(
            **{**COLE.__dict__, "ajustes": {
                date(2026, 12, 2): Adjustment(omitir=True),
                date(2026, 12, 16): Adjustment(fecha=date(2027, 1, 8), monto=Dec("2000")),
            }}
        )  # fmt: skip
        assert month_occurrences([cole], {}, 2026, 12) == []
        jan = month_occurrences([cole], {}, 2027, 1)
        moved = [o for o in jan if o.aplazada]
        assert len(moved) == 1 and moved[0].monto == Dec("2000.00") and moved[0].original == date(2026, 12, 16)

    def test_numero_de_pago(self):
        r = RecurringDef(
            id=9, nombre="Lentes", tipo="gasto", monto=Dec("500"),
            schedule=Schedule(Frequency.MONTHLY, dia=5, desde=date(2026, 11, 1), num_pagos=3),
        )  # fmt: skip
        occ = month_occurrences([r], {}, 2026, 12)
        assert (occ[0].numero, occ[0].total) == (2, 3)


class TestQuincenas:
    def test_queda_por_quincena_con_arrastre(self):
        links = {(1, date(2026, 12, 2)): [LinkedPayment(10, date(2026, 12, 2), Dec("2475"))]}
        occ = month_occurrences([COLE, NOMINA, STARTV], links, 2026, 12)
        movs = [
            PlainMovement(20, date(2026, 12, 3), "gasto", Dec("500")),
            PlainMovement(21, date(2026, 12, 3), "gasto", Dec("800"), con_credito=True),  # deuda, no sale
            PlainMovement(22, date(2026, 12, 18), "gasto", Dec("1200"), programado=True, nota="Pago Cristino"),
        ]
        cards = uno_payments()
        q1, q2 = fortnights(occ, movs, cards, 2026, 12)
        # Q1: entra 13,000 − colegiatura 2,475 − Uno (6 y 13 dic) − otros 500. Star TV va a crédito: no sale.
        assert q1.entra == Dec("13000.00")
        assert q1.fijos == Dec("2775.00") and q1.fijos_efectivo == Dec("2475.00")
        assert q1.tarjetas_pendiente == Dec("343.54")  # 125.86 + 217.68
        assert q1.queda == Dec("9681.46")
        # Q2: 13,000 − 2,475 − 1,200 programado + arrastre (el pago semanal del 20 no aplica con plan mínimo)
        assert q2.arrastre == Dec("9681.46")
        assert q2.queda == Dec("19006.46")
        assert [p.nota for p in q2.programados] == ["Pago Cristino"]


def test_pagos_huerfanos_prefieren_la_ocurrencia_libre_mas_cercana():
    links = {
        (1, date(2026, 12, 3)): [LinkedPayment(1, date(2026, 12, 3), Dec("2475"))],  # el día ya no existe
        (1, date(2026, 11, 20)): [LinkedPayment(2, date(2026, 11, 20), Dec("2475"))],
    }
    dic = month_occurrences([COLE], links, 2026, 12)
    assert [(o.fecha.day, o.hecho) for o in dic] == [(2, True), (16, False)]
    nov = month_occurrences([COLE], links, 2026, 11)
    assert [(o.fecha.day, o.hecho) for o in nov] == [(2, False), (16, True)]
