"""Puente entre el ORM y el motor `finanzas_core`. Sin reglas de negocio propias."""

from __future__ import annotations

import calendar
from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from django.db.models import Q
from django.utils import timezone

import finanzas_core as core

from .models import BankSync, Card, Movement, Statement


def today() -> date:
    return timezone.localdate()


def terms_for(card: Card) -> core.CardTerms:
    return core.CardTerms(
        tasa_anual=card.tasa_anual,
        limite=card.limite,
        ciclo=core.Cycle(card.ciclo),
        dia_corte=card.dia_corte,
        dia_pago=card.dia_pago,
        corte_ancla=card.corte_ancla,
        dias_pago=card.dias_pago,
        minimo_pct=card.minimo_pct,
        cargo_atraso=card.cargo_atraso,
        anualidad=card.anualidad,
    )


def statement_for(st: Statement | None) -> core.Statement | None:
    if st is None:
        return None
    return core.Statement(
        corte=st.corte,
        limite_pago=st.limite_pago,
        saldo=st.saldo,
        no_intereses=st.no_intereses,
        minimo=st.minimo,
        minimo_con_msi=st.minimo_con_msi,
        pagado_previo=st.pagado_previo,
        intereses=st.intereses,
        iva=st.iva,
        comisiones=st.comisiones,
        inmediato=st.inmediato,
        msi=tuple(
            core.MsiPlan(cuota=core.D(m.get("cuota")), pendiente=core.D(m.get("pendiente")))
            for m in st.msi or []
            if m.get("cuota")
        ),
    )


def sync_for(s: BankSync | None) -> core.BankSync | None:
    if s is None:
        return None
    return core.BankSync(fecha=s.fecha, saldo=s.saldo, no_intereses=s.no_intereses, minimo=s.minimo)


def effective_movements(on: date):
    """Movimientos que ya ocurrieron: excluye programados y fechas futuras."""
    return Movement.objects.filter(programado=False, fecha__lte=on)


def statuses_for(cards: Iterable[Card], on: date | None = None) -> dict[int, core.CardStatus]:
    """Estado de varias tarjetas con 3 consultas en total (sin N+1)."""
    on = on or today()
    cards = [c for c in cards if c.tipo == Card.Kind.CREDIT]
    ids = [c.id for c in cards]
    if not ids:
        return {}

    latest_st: dict[int, Statement] = {}
    for st in Statement.objects.filter(tarjeta_id__in=ids).order_by("tarjeta_id", "-corte"):
        latest_st.setdefault(st.tarjeta_id, st)
    latest_sync: dict[int, BankSync] = {}
    for s in BankSync.objects.filter(tarjeta_id__in=ids).order_by("tarjeta_id", "-fecha", "-creado"):
        latest_sync.setdefault(s.tarjeta_id, s)

    txns: dict[int, list[core.Txn]] = defaultdict(list)
    rows = (
        effective_movements(on)
        .filter(
            Q(tipo=Movement.Kind.EXPENSE, medio_id__in=ids) | Q(tipo=Movement.Kind.CARD_PAYMENT, destino_id__in=ids)
        )
        .values_list("fecha", "tipo", "monto", "meses", "medio_id", "destino_id")
    )
    for fecha, tipo, monto, meses, medio_id, destino_id in rows:
        if tipo == Movement.Kind.EXPENSE:
            txns[medio_id].append(core.Txn(fecha, core.TxnKind.CHARGE, monto, meses or 1))
        else:
            txns[destino_id].append(core.Txn(fecha, core.TxnKind.PAYMENT, monto))

    return {
        c.id: core.card_status(
            terms_for(c),
            txns[c.id],
            on,
            statement=statement_for(latest_st.get(c.id)),
            sync=sync_for(latest_sync.get(c.id)),
            saldo_inicial=c.saldo_inicial,
        )
        for c in cards
    }


def month_summary(year: int, month: int, on: date | None = None) -> core.MonthSummary:
    on = on or today()
    first, last = date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
    rows = (
        effective_movements(on)
        .filter(fecha__range=(first, last))
        .values_list("tipo", "monto", "categoria__nombre", "medio__tipo")
    )
    return core.month_summary(
        core.Entry(tipo, monto, cat, con_credito=medio_tipo == Card.Kind.CREDIT)
        for tipo, monto, cat, medio_tipo in rows
    )
