"""Tipos del dominio. Inmutables y sin dependencias de Django."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum

from .money import ZERO


class Cycle(StrEnum):
    MONTHLY = "mensual"
    WEEKLY = "semanal"


class TxnKind(StrEnum):
    CHARGE = "cargo"
    PAYMENT = "abono"


@dataclass(frozen=True)
class CardTerms:
    """Condiciones de una tarjeta de crédito."""

    tasa_anual: Decimal
    limite: Decimal = ZERO
    ciclo: Cycle = Cycle.MONTHLY
    dia_corte: int | None = None
    dia_pago: int | None = None
    corte_ancla: date | None = None
    """Solo ciclo semanal: fecha de cualquier corte conocido."""
    dias_pago: int | None = None
    """Solo ciclo semanal: días entre el corte y la fecha límite."""
    minimo_pct: Decimal | None = None
    """Mínimo como % del saldo (Uno: 20). Se compara con la regla de Banxico."""
    cargo_atraso: Decimal | None = None
    anualidad: Decimal = ZERO


@dataclass(frozen=True)
class MsiPlan:
    """Compra a meses sin intereses tal como viene en el estado de cuenta."""

    cuota: Decimal
    pendiente: Decimal


@dataclass(frozen=True)
class Statement:
    """Estado de cuenta (subido en PDF o capturado a mano)."""

    corte: date
    limite_pago: date
    saldo: Decimal
    no_intereses: Decimal
    minimo: Decimal
    minimo_con_msi: Decimal = ZERO
    pagado_previo: Decimal = ZERO
    """Abonos que el banco ya aplicó a este estado y no están registrados como movimiento."""
    intereses: Decimal = ZERO
    iva: Decimal = ZERO
    comisiones: Decimal = ZERO
    inmediato: bool = False
    msi: tuple[MsiPlan, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class BankSync:
    """Lo que el usuario copió de la app de su banco en una fecha."""

    fecha: date
    saldo: Decimal
    no_intereses: Decimal | None = None
    minimo: Decimal | None = None
    en_proceso: Decimal = ZERO
    """Cargos que el banco ya descontó del disponible pero aún no suma al saldo."""


@dataclass(frozen=True)
class Txn:
    """Cargo o abono a la tarjeta."""

    fecha: date
    kind: TxnKind
    monto: Decimal
    meses: int = 1
