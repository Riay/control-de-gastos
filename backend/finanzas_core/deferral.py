"""Costo estimado de aplazar el pago de una tarjeta."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .cards import CardStatus, period_rate
from .money import ZERO, D, q
from .types import CardTerms


@dataclass(frozen=True)
class DeferralQuote:
    intereses: Decimal
    comision: Decimal
    total_costo: Decimal
    total_a_pagar: Decimal
    minimo_vence_antes: bool
    """True si el mínimo queda sin cubrir en su fecha: habrá cargo por atraso y reporte al buró."""


def quote_deferral(
    terms: CardTerms,
    status: CardStatus,
    fecha_original: date,
    nueva_fecha: date,
    falta: Decimal,
    comision: Decimal | None = None,
) -> DeferralQuote:
    """Intereses de un ciclo (mes o semana) sobre el revolvente más la comisión por atraso.

    Se cobra un ciclo completo porque al no pagar a tiempo se pierde el periodo de gracia.
    `comision` por defecto es el cargo por atraso de la tarjeta, solo si el mínimo queda pendiente.
    """
    late = status.minimo > 0 and nueva_fecha > fecha_original
    intereses = q(status.revolvente * period_rate(terms))
    if comision is None:
        comision = D(terms.cargo_atraso) if late and terms.cargo_atraso else ZERO
    costo = q(intereses + D(comision))
    return DeferralQuote(
        intereses=intereses,
        comision=q(comision),
        total_costo=costo,
        total_a_pagar=q(D(falta) + costo),
        minimo_vence_antes=late,
    )
