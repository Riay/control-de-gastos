"""Resumen mensual en base a efectivo.

Un gasto con tarjeta de crédito no sale de tu bolsa: se vuelve deuda. Sale cuando pagas la tarjeta.
Por eso el disponible es: ingresos − gastos en efectivo/débito − pagos a tarjetas − ahorro.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import Decimal

from .money import ZERO, D, q

KINDS = ("gasto", "ingreso", "pago", "ahorro")


@dataclass(frozen=True)
class Entry:
    tipo: str
    monto: Decimal
    categoria: str | None = None
    con_credito: bool = False


@dataclass(frozen=True)
class MonthSummary:
    ingresos: Decimal
    gastos: Decimal
    gastos_efectivo: Decimal
    gastos_credito: Decimal
    pagos_tarjetas: Decimal
    ahorro: Decimal
    disponible: Decimal
    por_categoria: dict[str, Decimal] = field(default_factory=dict)


def month_summary(entries: Iterable[Entry]) -> MonthSummary:
    tot = dict.fromkeys(KINDS, ZERO)
    credito = ZERO
    cats: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for e in entries:
        if e.tipo not in tot:
            raise ValueError(f"Tipo de movimiento desconocido: {e.tipo}")
        m = D(e.monto)
        tot[e.tipo] += m
        if e.tipo == "gasto":
            cats[e.categoria or "Otros"] += m
            if e.con_credito:
                credito += m
    efectivo = tot["gasto"] - credito
    return MonthSummary(
        ingresos=q(tot["ingreso"]),
        gastos=q(tot["gasto"]),
        gastos_efectivo=q(efectivo),
        gastos_credito=q(credito),
        pagos_tarjetas=q(tot["pago"]),
        ahorro=q(tot["ahorro"]),
        disponible=q(tot["ingreso"] - efectivo - tot["pago"] - tot["ahorro"]),
        por_categoria={k: q(v) for k, v in sorted(cats.items(), key=lambda kv: -kv[1])},
    )
