"""Estado de una tarjeta de crédito: deuda, intereses, pago mínimo y pago para no generar intereses.

Reglas (México):
- Intereses del mes = saldo revolvente × tasa anual / 12 × IVA.
  En ciclo semanal se usan 7 días: saldo × tasa / 360 × 7 × IVA.
- Pago mínimo estimado (regla Banxico) = max(1.5 % del revolvente + intereses, 1.25 % del límite)
  + mensualidades MSI. Si la tarjeta define `minimo_pct`, también se compara contra ese % del saldo.
- Si hay un estado de cuenta vigente, sus montos reales ganan sobre los estimados. Un estado sigue
  vigente hasta el siguiente corte, aunque ya haya pasado su fecha límite (así lo usan los bancos);
  si queda mínimo pendiente después de la fecha límite, se marca como vencido.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .cycles import cuts_since, months_between
from .money import IVA, ZERO, D, pos, q
from .types import BankSync, CardTerms, Cycle, Statement, Txn, TxnKind


@dataclass(frozen=True)
class CardStatus:
    saldo: Decimal
    revolvente: Decimal
    msi_mensual: Decimal
    msi_pendiente: Decimal
    interes_mensual: Decimal
    minimo: Decimal
    para_no_intereses: Decimal
    minimo_estado: Decimal
    no_intereses_estado: Decimal
    abonado_estado: Decimal
    estado_vigente: bool
    vencido: bool
    """Pasó la fecha límite del estado vigente y el mínimo no está cubierto."""
    fecha_limite: date | None
    corte: date | None
    inmediato: bool
    cargos_desde_corte: Decimal
    abonos_desde_corte: Decimal
    uso: Decimal
    disponible: Decimal
    costo_mensual: Decimal


def period_rate(terms: CardTerms) -> Decimal:
    """Tasa con IVA de un ciclo: un mes o una semana."""
    tasa = D(terms.tasa_anual) / 100
    if terms.ciclo is Cycle.WEEKLY:
        return tasa * 7 / 360 * IVA
    return tasa / 12 * IVA


def estimate_minimum(terms: CardTerms, saldo: Decimal) -> Decimal:
    """Mínimo estimado sobre un saldo sin MSI."""
    saldo = pos(saldo)
    candidates = [
        Decimal("0.015") * saldo + saldo * period_rate(terms),
        Decimal("0.0125") * D(terms.limite),
    ]
    if terms.minimo_pct:
        candidates.append(D(terms.minimo_pct) / 100 * saldo)
    return q(min(saldo, max(candidates)))


def card_status(
    terms: CardTerms,
    txns: Iterable[Txn],
    today: date,
    statement: Statement | None = None,
    sync: BankSync | None = None,
    saldo_inicial: Decimal = ZERO,
) -> CardStatus:
    txns = list(txns)
    e = statement
    anchor = sync if sync and (e is None or sync.fecha >= e.corte) else None
    pagado_previo = D(e.pagado_previo) if e else ZERO

    if anchor:
        saldo = D(anchor.saldo) + D(anchor.en_proceso)
    elif e:
        saldo = D(e.saldo) - pagado_previo
    else:
        saldo = D(saldo_inicial)

    msi_mes = msi_pend = ZERO
    cuts_monthly = cuts_since(CardTerms(tasa_anual=terms.tasa_anual), e.corte, today) if e else 0
    cuts_cycle = cuts_since(terms, e.corte, today) if e else 0
    if e:
        for plan in e.msi:
            if plan.cuota <= 0:
                continue
            restantes = max(0, round(plan.pendiente / plan.cuota) - cuts_monthly)
            if restantes > 0:
                msi_mes += plan.cuota
                msi_pend += plan.cuota * restantes

    cargos_corte = abonos_corte = abonos_ancla = ZERO
    for t in txns:
        after_cut = e is None or t.fecha > e.corte
        after_anchor = t.fecha > anchor.fecha if anchor else after_cut
        monto = D(t.monto)
        if t.kind is TxnKind.CHARGE:
            if after_cut:
                cargos_corte += monto
            if not after_anchor:
                continue
            saldo += monto
            if t.meses > 1:
                cuota = monto / t.meses
                pagadas = min(t.meses, max(0, months_between(t.fecha, today)))
                restantes = t.meses - pagadas
                if restantes > 0:
                    msi_mes += cuota
                    msi_pend += cuota * restantes
        else:
            if after_cut:
                abonos_corte += monto
            if after_anchor:
                saldo -= monto
                abonos_ancla += monto

    saldo = pos(saldo)
    msi_pend = min(msi_pend, saldo)
    rev = pos(saldo - msi_pend)
    interes_mes = rev * D(terms.tasa_anual) / 100 / 12 * IVA
    interes_ciclo = rev * period_rate(terms)
    candidates = [Decimal("0.015") * rev + interes_ciclo, Decimal("0.0125") * D(terms.limite)]
    if terms.minimo_pct:
        candidates.append(D(terms.minimo_pct) / 100 * rev)
    minimo = min(saldo, max(candidates) + min(msi_mes, msi_pend))
    sin_int = rev + msi_mes
    vigente = False
    fecha_limite = None
    minimo_estado = no_int_estado = ZERO

    if e and cuts_cycle == 0:
        vigente = True
        fecha_limite = e.limite_pago
        minimo_estado = pos((e.minimo_con_msi or e.minimo) - pagado_previo)
        no_int_estado = pos(e.no_intereses - pagado_previo)
        if anchor and anchor.no_intereses is not None:
            sin_int = pos(anchor.no_intereses - abonos_ancla)
            minimo = pos((anchor.minimo or ZERO) - abonos_ancla)
        else:
            sin_int = pos(no_int_estado - abonos_corte)
            minimo = pos(minimo_estado - abonos_corte)

    costo = (D(e.intereses) + D(e.iva) + D(e.comisiones)) if e else interes_mes + D(terms.anualidad) * IVA / 12
    limite = D(terms.limite)
    return CardStatus(
        saldo=q(saldo),
        revolvente=q(rev),
        msi_mensual=q(msi_mes),
        msi_pendiente=q(msi_pend),
        interes_mensual=q(interes_mes),
        minimo=q(minimo),
        para_no_intereses=q(sin_int),
        minimo_estado=q(minimo_estado),
        no_intereses_estado=q(no_int_estado),
        abonado_estado=q(abonos_corte + pagado_previo) if vigente else ZERO,
        estado_vigente=vigente,
        vencido=vigente and (e.inmediato or today > e.limite_pago) and minimo > 0,
        fecha_limite=fecha_limite,
        corte=e.corte if e else None,
        inmediato=bool(e and e.inmediato),
        cargos_desde_corte=q(cargos_corte),
        abonos_desde_corte=q(abonos_corte),
        uso=(saldo / limite).quantize(Decimal("0.0001")) if limite > 0 else ZERO,
        disponible=q(pos(limite - saldo)),
        costo_mensual=q(costo),
    )


def payoff_periods(terms: CardTerms, saldo: Decimal, pago: Decimal, max_periods: int = 520) -> int | None:
    """Ciclos para liquidar pagando `pago` por ciclo sin compras nuevas. None si no alcanza ni para intereses."""
    saldo, pago = D(saldo), D(pago)
    rate = period_rate(terms)
    if pago <= saldo * rate:
        return None
    n = 0
    while saldo > Decimal("0.5") and n < max_periods:
        saldo = saldo * (1 + rate) - pago
        n += 1
    return n
