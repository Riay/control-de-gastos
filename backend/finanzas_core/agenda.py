"""Agenda del mes por quincena: fijos, programados y pagos de tarjeta.

Responde "¿qué tengo que pagar y cuánto me queda?" para cada mitad del mes.
La segunda quincena arrastra lo que sobró (o faltó) de la primera.
"""

from __future__ import annotations

import calendar
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal

from .cards import CardStatus, estimate_minimum
from .cycles import day_in, last_weekly_cut
from .money import ZERO, D, pos, q
from .recurring import Schedule, occurrences
from .types import CardTerms, Cycle

# --------------------------------------------------------------------------- fijos


@dataclass(frozen=True)
class Adjustment:
    """Cambio a una sola ocurrencia, guardado por su fecha original."""

    fecha: date | None = None
    monto: Decimal | None = None
    omitir: bool = False
    deuda_id: int | None = None
    """Lo que faltaba se pasó a una deuda sin fecha: ya no se pide en la quincena."""


@dataclass(frozen=True)
class RecurringDef:
    id: int
    nombre: str
    tipo: str  # "gasto" | "ingreso"
    monto: Decimal
    schedule: Schedule
    con_credito: bool = False
    ajustes: Mapping[date, Adjustment] = field(default_factory=dict)


@dataclass(frozen=True)
class LinkedPayment:
    """Movimiento que paga (o abona a) una ocurrencia."""

    id: int
    fecha: date
    monto: Decimal
    con_credito: bool = False


@dataclass(frozen=True)
class Occurrence:
    recurrente_id: int
    nombre: str
    tipo: str
    original: date
    fecha: date
    numero: int
    total: int | None
    monto: Decimal
    pagado: Decimal
    pagado_efectivo: Decimal
    con_credito: bool
    movimientos: tuple[int, ...]
    deuda_id: int | None = None

    @property
    def falta(self) -> Decimal:
        return q(ZERO) if self.deuda_id else q(pos(self.monto - self.pagado))

    @property
    def hecho(self) -> bool:
        return bool(self.deuda_id) or (bool(self.movimientos) and self.falta <= 0)

    @property
    def en_quincena(self) -> Decimal:
        """Lo que esta ocurrencia pesa en la quincena: si se pasó a deudas, solo lo ya pagado."""
        return self.pagado if self.deuda_id else self.monto

    @property
    def parcial(self) -> bool:
        return self.pagado > 0 and self.falta > 0

    @property
    def aplazada(self) -> bool:
        return self.fecha != self.original


def month_range(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def _attach_orphans(
    originals: Sequence[date], linked: Mapping[date, Sequence[LinkedPayment]]
) -> dict[date, list[LinkedPayment]]:
    """Liga cada pago a una ocurrencia actual del fijo.

    Un pago queda "huérfano" cuando su fecha de ocurrencia ya no existe en el calendario del fijo
    (se cambió el día de pago, venía de la versión anterior sin fecha, etc.). Se asigna a la
    ocurrencia del mismo mes más cercana, prefiriendo las que no tienen pagos propios.
    """
    gen = set(originals)
    out: dict[date, list[LinkedPayment]] = {d: list(ps) for d, ps in linked.items() if d in gen}
    for key, payments in sorted(linked.items()):
        if key in gen:
            continue
        same_month = [o for o in originals if (o.year, o.month) == (key.year, key.month)]
        if not same_month:
            continue
        free = [o for o in same_month if o not in out] or same_month
        target = min(free, key=lambda o: (abs((o - key).days), o))
        out.setdefault(target, []).extend(payments)
    return out


def month_occurrences(
    recs: Iterable[RecurringDef],
    links: Mapping[tuple[int, date], Sequence[LinkedPayment]],
    year: int,
    month: int,
) -> list[Occurrence]:
    """Ocurrencias cuya fecha efectiva (tras aplazar) cae en el mes.

    Se revisan dos meses hacia adelante para capturar ocurrencias aplazadas hacia este mes.
    `links` va por (fijo, fecha de ocurrencia); los pagos huérfanos se reubican (ver _attach_orphans).
    """
    until = day_in(year, month + 2, 31)
    by_rec: dict[int, dict[date, Sequence[LinkedPayment]]] = {}
    for (rid, d), ps in links.items():
        by_rec.setdefault(rid, {})[d] = ps
    out: list[Occurrence] = []
    for r in recs:
        total = r.schedule.num_pagos
        originals = occurrences(r.schedule, until)
        rec_links = _attach_orphans(originals, by_rec.get(r.id, {}))
        for idx, orig in enumerate(originals, start=1):
            aj = r.ajustes.get(orig, Adjustment())
            if aj.omitir and not aj.deuda_id:
                continue
            eff = aj.fecha or orig
            if (eff.year, eff.month) != (year, month):
                continue
            paid = rec_links.get(orig, ())
            out.append(
                Occurrence(
                    recurrente_id=r.id,
                    nombre=r.nombre,
                    tipo=r.tipo,
                    original=orig,
                    fecha=eff,
                    numero=idx,
                    total=total,
                    monto=q(aj.monto if aj.monto is not None else r.monto),
                    pagado=q(sum((D(p.monto) for p in paid), ZERO)),
                    pagado_efectivo=q(sum((D(p.monto) for p in paid if not p.con_credito), ZERO)),
                    con_credito=r.con_credito,
                    movimientos=tuple(p.id for p in paid),
                    deuda_id=aj.deuda_id,
                )
            )
    return sorted(out, key=lambda o: (o.fecha, o.nombre))


# --------------------------------------------------------------------------- tarjetas


@dataclass(frozen=True)
class PaymentPlan:
    modo: str = "minimo"  # "minimo" | "fijo" | "total"
    monto: Decimal | None = None


@dataclass(frozen=True)
class DeferralInfo:
    clave: date
    nueva_fecha: date
    intereses: Decimal = ZERO
    comision: Decimal = ZERO

    @property
    def costo(self) -> Decimal:
        return q(D(self.intereses) + D(self.comision))


@dataclass(frozen=True)
class CardPayment:
    tarjeta_id: int
    nombre: str
    clave: date
    """Identifica el pago para aplazarlo: fecha límite (o corte si es de pago inmediato)."""
    fecha: date
    real: bool
    monto: Decimal
    pagado: Decimal
    falta: Decimal
    hecho: bool
    vencido: bool
    futuro: bool
    semanal: bool = False
    aplazado_de: date | None = None
    costo_aplazar: Decimal = ZERO
    opcional: Decimal = ZERO
    """Ya cubriste lo que pide tu plan; esto falta para no generar intereses."""


def plan_amount(terms: CardTerms, plan: PaymentPlan, st: CardStatus, real: bool, base: Decimal) -> Decimal:
    if plan.modo == "fijo":
        return D(plan.monto)
    if plan.modo == "total":
        return st.no_intereses_estado if real else D(base)
    return st.minimo_estado if real else estimate_minimum(terms, base)


def _paid_between(payments: Sequence[tuple[date, Decimal]], start: date, end: date, inclusive_start: bool) -> Decimal:
    return sum(
        (D(m) for f, m in payments if (f >= start if inclusive_start else f > start) and f <= end),
        ZERO,
    )


def _real_item(card_id: int, nombre: str, terms: CardTerms, plan: PaymentPlan, st: CardStatus, today: date):
    if st.para_no_intereses <= 0 and st.abonos_desde_corte <= 0:
        return None
    goal = plan_amount(terms, plan, st, True, ZERO)
    falta = ZERO
    if st.para_no_intereses > 0:
        falta = min(st.para_no_intereses, max(st.minimo, goal - st.abonos_desde_corte))
    clave = st.corte if st.inmediato else st.fecha_limite
    return CardPayment(
        tarjeta_id=card_id,
        nombre=nombre,
        clave=clave,
        fecha=today if st.inmediato else st.fecha_limite,
        real=True,
        monto=q(st.abonado_estado + falta),
        pagado=st.abonado_estado,
        falta=q(falta),
        hecho=falta <= 0,
        opcional=st.para_no_intereses if falta <= 0 else ZERO,
        vencido=st.vencido,
        futuro=False,
        semanal=terms.ciclo is Cycle.WEEKLY,
    )


def _projected(card_id, nombre, terms, plan, st, due: date, paid: Decimal, base: Decimal, today: date, semanal=False):
    amt = q(min(base, plan_amount(terms, plan, st, False, base)))
    if amt <= 0 and paid <= 0:
        return None
    return CardPayment(
        tarjeta_id=card_id,
        nombre=nombre,
        clave=due,
        fecha=due,
        real=False,
        monto=amt,
        pagado=q(paid),
        falta=q(pos(amt - paid)),
        hecho=paid >= amt - Decimal("0.005"),
        vencido=due < today and paid < amt - Decimal("0.005"),
        futuro=(due.year, due.month) > (today.year, today.month),
        semanal=semanal,
    )


def _monthly_items(card_id, nombre, terms, plan, st, payments, year, month, today) -> list[CardPayment]:
    out: list[CardPayment] = []
    cur = (today.year, today.month)
    prev_cur = day_in(today.year, today.month - 1, 1)
    for first in (day_in(year, month - 1, 1), date(year, month, 1)):
        nk = (first.year, first.month)
        if nk < (prev_cur.year, prev_cur.month):
            continue
        if st.estado_vigente:
            ref = today if st.inmediato else st.fecha_limite
            lk = (ref.year, ref.month)
            if lk == nk:
                if it := _real_item(card_id, nombre, terms, plan, st, today):
                    out.append(it)
                continue
            if nk < lk:
                continue
        if not terms.dia_pago:
            continue
        due = day_in(first.year, first.month, terms.dia_pago)
        paid = _paid_between(payments, due - timedelta(days=25), today, True) if nk <= cur else ZERO
        if it := _projected(card_id, nombre, terms, plan, st, due, paid, st.saldo + paid, today):
            out.append(it)
    return out


def _weekly_items(card_id, nombre, terms, plan, st, payments, year, month, today) -> list[CardPayment]:
    out: list[CardPayment] = []
    _, last = month_range(year, month)
    if st.estado_vigente and (it := _real_item(card_id, nombre, terms, plan, st, today)):
        out.append(it)
    cut = st.corte + timedelta(days=7) if st.estado_vigente and st.corte else last_weekly_cut(terms, today)
    if cut is None:
        return out
    dp = timedelta(days=terms.dias_pago or 0)
    base = pos(st.saldo - (out[0].falta if out and not out[0].hecho else ZERO)) if st.estado_vigente else st.saldo
    first = True
    for _ in range(70):
        due = cut + dp
        if due > last or base <= Decimal("0.5") or (not first and plan.modo != "fijo"):
            break
        paid = _paid_between(payments, cut, today, False) if first and not st.estado_vigente and cut <= today else ZERO
        b = base + paid
        it = _projected(card_id, nombre, terms, plan, st, due, paid, b, today, semanal=True)
        first = False
        if it:
            base = pos(b - it.monto)
            out.append(replace(it, futuro=cut > today))
        cut += timedelta(days=7)
    return out


def card_payments(
    card_id: int,
    nombre: str,
    terms: CardTerms,
    plan: PaymentPlan,
    st: CardStatus,
    payments: Sequence[tuple[date, Decimal]],
    year: int,
    month: int,
    today: date,
    deferral: DeferralInfo | None = None,
) -> list[CardPayment]:
    """Pagos de una tarjeta cuya fecha (tras aplazar) cae en el mes.

    `payments` son los pagos registrados a la tarjeta (fecha, monto) que ya ocurrieron.
    Los meses anteriores al actual no muestran pagos de tarjeta: su historia está en Movimientos.
    """
    if (year, month) < (today.year, today.month):
        return []
    fn = _weekly_items if terms.ciclo is Cycle.WEEKLY else _monthly_items
    items = fn(card_id, nombre, terms, plan, st, payments, year, month, today)
    out = []
    for it in items:
        if deferral and deferral.clave == it.clave:
            extra = deferral.costo
            it = replace(
                it,
                fecha=deferral.nueva_fecha,
                aplazado_de=it.fecha,
                costo_aplazar=extra,
                falta=it.falta if it.hecho else q(it.falta + extra),
                vencido=not it.hecho and deferral.nueva_fecha < today,
                futuro=(deferral.nueva_fecha.year, deferral.nueva_fecha.month) > (today.year, today.month),
            )
        if (it.fecha.year, it.fecha.month) == (year, month):
            out.append(it)
    return sorted(out, key=lambda i: i.fecha)


# --------------------------------------------------------------------------- quincenas


@dataclass(frozen=True)
class PlainMovement:
    """Movimiento que no es pago de un fijo."""

    id: int
    fecha: date
    tipo: str
    monto: Decimal
    nota: str = ""
    con_credito: bool = False
    programado: bool = False


@dataclass(frozen=True)
class Fortnight:
    desde: date
    hasta: date
    ocurrencias: tuple[Occurrence, ...]
    programados: tuple[PlainMovement, ...]
    tarjetas: tuple[CardPayment, ...]
    entra: Decimal
    fijos: Decimal
    fijos_efectivo: Decimal
    pagado: Decimal
    tarjetas_pendiente: Decimal
    otros: Decimal
    arrastre: Decimal
    queda: Decimal


def fortnights(
    occs: Sequence[Occurrence],
    movements: Sequence[PlainMovement],
    cards: Sequence[CardPayment],
    year: int,
    month: int,
) -> tuple[Fortnight, Fortnight]:
    _, last = month_range(year, month)
    bounds = [(date(year, month, 1), date(year, month, 15)), (date(year, month, 16), last)]
    result: list[Fortnight] = []
    carry = ZERO
    for i, (a, b) in enumerate(bounds):

        def inside(d: date, a=a, b=b) -> bool:
            return a <= d <= b

        oc = tuple(o for o in occs if inside(o.fecha))
        pl = tuple(sorted((m for m in movements if m.programado and inside(m.fecha)), key=lambda m: m.fecha))
        ot = [m for m in movements if not m.programado and inside(m.fecha)]
        tc = tuple(sorted((c for c in cards if inside(c.fecha)), key=lambda c: c.fecha))

        gastos = [o for o in oc if o.tipo == "gasto"]
        entra = (
            sum((o.en_quincena for o in oc if o.tipo == "ingreso"), ZERO)
            + sum((m.monto for m in pl if m.tipo == "ingreso"), ZERO)
            + sum((m.monto for m in ot if m.tipo == "ingreso"), ZERO)
        )
        fijos = sum((o.en_quincena for o in gastos), ZERO) + sum((m.monto for m in pl if m.tipo != "ingreso"), ZERO)
        fijos_ef = sum(
            (o.pagado_efectivo + (ZERO if o.hecho or o.con_credito else o.falta) for o in gastos), ZERO
        ) + sum((m.monto for m in pl if m.tipo != "ingreso" and not m.con_credito), ZERO)
        pagado = sum((min(o.pagado, o.monto) for o in gastos), ZERO)
        tarjetas = sum((c.falta for c in tc if not c.hecho), ZERO)
        otros = sum(
            (m.monto for m in ot if (m.tipo == "gasto" and not m.con_credito) or m.tipo in ("pago", "ahorro")), ZERO
        )
        queda = entra - fijos_ef - tarjetas - otros + carry
        result.append(
            Fortnight(
                desde=a,
                hasta=b,
                ocurrencias=oc,
                programados=pl,
                tarjetas=tc,
                entra=q(entra),
                fijos=q(fijos),
                fijos_efectivo=q(fijos_ef),
                pagado=q(pagado),
                tarjetas_pendiente=q(tarjetas),
                otros=q(otros),
                arrastre=q(carry) if i else ZERO,
                queda=q(queda),
            )
        )
        carry = queda
    return result[0], result[1]
