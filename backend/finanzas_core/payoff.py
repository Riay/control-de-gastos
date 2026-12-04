"""Plan para salir de deudas de tarjetas: simulación mes a mes.

Cada mes, en este orden:
1. Cada tarjeta genera intereses sobre su revolvente (saldo − MSI pendiente) × tasa/12 × IVA.
2. Se cubre el mínimo de todas (regla Banxico + mensualidades MSI) con el presupuesto.
3. Lo que sobra va completo a la tarjeta prioritaria según la estrategia:
   - avalancha: primero la tasa más alta → pagas menos intereses;
   - bola de nieve: primero el saldo más chico → liquidas antes una tarjeta.

Supone que no hay compras nuevas. Es una herramienta de planeación, no asesoría financiera.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum

from .money import IVA, ZERO, D, pos, q

ONE = Decimal("1")
MAX_MONTHS = 360


class Strategy(StrEnum):
    AVALANCHE = "avalancha"
    SNOWBALL = "bola_de_nieve"


@dataclass(frozen=True)
class DebtInput:
    nombre: str
    saldo: Decimal
    tasa_anual: Decimal
    limite: Decimal = ZERO
    msi_pendiente: Decimal = ZERO
    msi_mensual: Decimal = ZERO


@dataclass(frozen=True)
class PaidOff:
    nombre: str
    mes: int


@dataclass(frozen=True)
class PayoffResult:
    estrategia: Strategy
    presupuesto: Decimal
    meses: int
    intereses: Decimal
    termina: bool
    """False si con ese presupuesto la deuda no baja (o tardaría más de 30 años)."""
    falta_para_minimos: bool
    """True si algún mes el presupuesto no alcanzó para cubrir todos los mínimos."""
    orden: tuple[PaidOff, ...]
    serie: tuple[Decimal, ...] = field(repr=False)
    """Deuda total al inicio y al final de cada mes."""


def _minimum(d: dict, interes: Decimal) -> Decimal:
    rev = pos(d["saldo"] - d["msi_p"])
    base = max(Decimal("0.015") * rev + interes, Decimal("0.0125") * d["limite"])
    return min(d["saldo"], base + min(d["msi_m"], d["msi_p"]))


def minimum_total(debts: Sequence[DebtInput]) -> Decimal:
    """Suma de los mínimos de este mes: lo menos que hay que pagar para no caer en atraso."""
    total = ZERO
    for x in debts:
        d = {"saldo": D(x.saldo), "msi_p": D(x.msi_pendiente), "msi_m": D(x.msi_mensual), "limite": D(x.limite)}
        interes = pos(d["saldo"] - d["msi_p"]) * D(x.tasa_anual) / 100 / 12 * IVA
        total += _minimum(d, interes)
    return q(total)


def suggested_budget(debts: Sequence[DebtInput]) -> Decimal:
    """Mínimos redondeados a la centena + $1,000: un punto de partida que sí reduce la deuda."""
    if not debts:
        return ZERO
    return Decimal(math.ceil(minimum_total(debts) / 100) * 100 + 1000)


def simulate(debts: Sequence[DebtInput], budget: Decimal, strategy: Strategy) -> PayoffResult:
    budget = D(budget)
    ds = [
        {
            "nombre": x.nombre,
            "saldo": D(x.saldo),
            "rate": D(x.tasa_anual) / 100 / 12,
            "limite": D(x.limite),
            "msi_p": D(x.msi_pendiente),
            "msi_m": D(x.msi_mensual),
            "done": 0,
        }
        for x in debts
        if D(x.saldo) > ONE
    ]
    serie = [sum((d["saldo"] for d in ds), ZERO)]
    orden: list[PaidOff] = []
    month = 0
    interest = ZERO
    short = False

    def active():
        return [d for d in ds if d["saldo"] > ONE]

    while active() and month < MAX_MONTHS:
        month += 1
        available = budget
        for d in active():
            i = pos(d["saldo"] - d["msi_p"]) * d["rate"] * IVA
            d["saldo"] += i
            interest += i
            d["min"] = _minimum(d, i)
        for d in active():
            pay = min(d["min"], available)
            if pay < d["min"]:
                short = True
            d["saldo"] -= pay
            available -= pay
            d["msi_p"] = pos(d["msi_p"] - d["msi_m"])
        if strategy is Strategy.AVALANCHE:
            priority = sorted(active(), key=lambda d: (-d["rate"], d["saldo"]))
        else:
            priority = sorted(active(), key=lambda d: (d["saldo"], -d["rate"]))
        for d in priority:
            if available <= 0:
                break
            pay = min(d["saldo"], available)
            d["saldo"] -= pay
            available -= pay
        for d in ds:
            if d["saldo"] <= ONE and not d["done"]:
                d["done"] = month
                orden.append(PaidOff(d["nombre"], month))
        serie.append(sum((pos(d["saldo"]) for d in ds), ZERO))
        # Si en un año la deuda no bajó, con este presupuesto no se termina nunca.
        if month > 24 and serie[month] >= serie[month - 12]:
            break

    return PayoffResult(
        estrategia=strategy,
        presupuesto=q(budget),
        meses=month,
        intereses=q(interest),
        termina=not active(),
        falta_para_minimos=short,
        orden=tuple(orden),
        serie=tuple(q(s) for s in serie),
    )
