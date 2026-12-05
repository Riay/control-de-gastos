"""Puente entre el ORM y el motor `finanzas_core`. Sin reglas de negocio propias."""

from __future__ import annotations

import calendar
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta

from django.db.models import Q
from django.utils import timezone

import finanzas_core as core
from finanzas_core.agenda import month_range as core_month_range

from .models import BankSync, Card, Category, Deferral, Movement, Recurring, Statement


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
    return core.BankSync(
        fecha=s.fecha, saldo=s.saldo, no_intereses=s.no_intereses, minimo=s.minimo, en_proceso=s.cargos_en_proceso
    )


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


# --------------------------------------------------------------------------- agenda

COSTO_APLAZAR_CATEGORIA = "Comisiones e intereses"


def _iso(value) -> date | None:
    try:
        return date.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None


def recurring_def(r: Recurring) -> core.RecurringDef:
    ajustes = {}
    for k, v in (r.ajustes or {}).items():
        if (orig := _iso(k)) and isinstance(v, dict):
            ajustes[orig] = core.Adjustment(
                fecha=_iso(v.get("f")),
                monto=core.D(v["monto"]) if v.get("monto") not in (None, "") else None,
                omitir=bool(v.get("omit")),
                deuda_id=v.get("deuda") if isinstance(v.get("deuda"), int) else None,
            )
    return core.RecurringDef(
        id=r.id,
        nombre=r.nombre,
        tipo=r.tipo,
        monto=r.monto,
        schedule=core.Schedule(
            frecuencia=core.Frequency(r.frecuencia),
            dia=r.dia,
            dia2=r.dia2,
            desde=r.desde,
            num_pagos=r.num_pagos,
            fecha_unica=r.fecha_unica,
        ),
        con_credito=bool(r.medio_id and r.medio.tipo == Card.Kind.CREDIT),
        ajustes=ajustes,
    )


def agenda(year: int, month: int, on: date | None = None):
    """Agenda del mes: (primera quincena, segunda quincena). 6 consultas en total."""
    on = on or today()
    first, last = core_month_range(year, month)
    recs = [recurring_def(r) for r in Recurring.objects.filter(activo=True).select_related("medio")]

    links: dict[tuple[int, date], list[core.LinkedPayment]] = defaultdict(list)
    window = (first - timedelta(days=100), last + timedelta(days=100))
    linked = Movement.objects.filter(
        Q(ocurrencia__range=window) | Q(ocurrencia__isnull=True, fecha__range=window),
        recurrente__isnull=False,
    ).values_list("id", "recurrente_id", "ocurrencia", "fecha", "monto", "medio__tipo")
    for mid, rid, occ, fecha, monto, medio_tipo in linked:
        # Sin fecha de ocurrencia (datos antiguos): se usa la fecha del pago y se reubica en el dominio.
        links[(rid, occ or fecha)].append(
            core.LinkedPayment(mid, fecha, monto, con_credito=medio_tipo == Card.Kind.CREDIT)
        )
    occs = core.month_occurrences(recs, links, year, month)

    plain = [
        core.PlainMovement(
            id=mid,
            fecha=fecha,
            tipo=tipo,
            monto=monto,
            nota=nota or "",
            con_credito=medio_tipo == Card.Kind.CREDIT,
            programado=programado,
        )
        for mid, fecha, tipo, monto, nota, medio_tipo, programado in Movement.objects.filter(
            recurrente__isnull=True, fecha__range=(first, last)
        ).values_list("id", "fecha", "tipo", "monto", "nota", "medio__tipo", "programado")
    ]

    cards = list(Card.objects.filter(tipo=Card.Kind.CREDIT, activo=True).select_related("aplazamiento"))
    statuses = statuses_for(cards, on)
    pays: dict[int, list[tuple[date, object]]] = defaultdict(list)
    for dest, fecha, monto in (
        effective_movements(on)
        .filter(tipo=Movement.Kind.CARD_PAYMENT, destino__in=cards, fecha__gte=on - timedelta(days=70))
        .values_list("destino_id", "fecha", "monto")
    ):
        pays[dest].append((fecha, monto))
    card_items = []
    for c in cards:
        ap = getattr(c, "aplazamiento", None)
        card_items += core.card_payments(
            c.id,
            c.nombre,
            terms_for(c),
            core.PaymentPlan(c.plan_modo, c.plan_monto),
            statuses[c.id],
            pays[c.id],
            year,
            month,
            on,
            deferral=core.DeferralInfo(ap.fecha_original, ap.nueva_fecha, ap.intereses, ap.comision) if ap else None,
        )
    return core.fortnights(occs, plain, card_items, year, month)


def charge_deferral_cost(card: Card, fecha: date) -> Movement | None:
    """Al primer pago de una tarjeta aplazada, registra el costo estimado como cargo a la tarjeta."""
    ap = Deferral.objects.filter(tarjeta=card, cargado=False).first()
    if ap is None or ap.intereses + ap.comision <= 0:
        return None
    cat, _ = Category.objects.get_or_create(nombre=COSTO_APLAZAR_CATEGORIA, tipo=Category.Kind.EXPENSE)
    mov = Movement.objects.create(
        fecha=fecha,
        tipo=Movement.Kind.EXPENSE,
        monto=ap.intereses + ap.comision,
        categoria=cat,
        medio=card,
        nota="Costo estimado por aplazar pago",
    )
    ap.cargado = True
    ap.save(update_fields=["cargado", "actualizado"])
    return mov


# --------------------------------------------------------------------------- plan de deudas


def payoff_plan(budget, strategy: core.Strategy, on: date | None = None) -> dict:
    """Simula ambas estrategias con los saldos actuales de las tarjetas de crédito activas."""
    cards = list(Card.objects.filter(tipo=Card.Kind.CREDIT, activo=True))
    statuses = statuses_for(cards, on)
    debts = [
        core.DebtInput(
            nombre=c.nombre,
            saldo=statuses[c.id].saldo,
            tasa_anual=c.tasa_anual,
            limite=c.limite,
            msi_pendiente=statuses[c.id].msi_pendiente,
            msi_mensual=statuses[c.id].msi_mensual,
        )
        for c in cards
        if statuses[c.id].saldo > 1
    ]
    sugerido = core.suggested_budget(debts)
    budget = core.D(budget) if budget not in (None, "") else sugerido
    results = {s: core.simulate(debts, budget, s) for s in core.Strategy}
    return {
        "deudas": debts,
        "minimos": core.minimum_total(debts),
        "sugerido": sugerido,
        "presupuesto": budget,
        "estrategia": strategy,
        "resultados": results,
    }
