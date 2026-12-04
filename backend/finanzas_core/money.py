"""Aritmética monetaria. Todo el dominio usa Decimal redondeado a centavos."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0")
IVA = Decimal("1.16")
"""Factor de IVA sobre intereses y comisiones (16 % en México)."""


def D(value: object) -> Decimal:
    """Convierte int, float, str o Decimal a Decimal sin arrastrar error binario."""
    if isinstance(value, Decimal):
        return value
    if value is None or value == "":
        return ZERO
    return Decimal(str(value))


def q(value: Decimal) -> Decimal:
    """Redondea a centavos (half-up, como los bancos)."""
    return D(value).quantize(CENT, rounding=ROUND_HALF_UP)


def pos(value: Decimal) -> Decimal:
    return max(ZERO, D(value))
