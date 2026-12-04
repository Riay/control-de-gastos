"""Fechas de corte y pago para tarjetas con ciclo mensual o semanal."""

from __future__ import annotations

import calendar
from datetime import date, timedelta

from .types import CardTerms, Cycle


def day_in(year: int, month: int, day: int) -> date:
    """Día `day` del mes, ajustado al último día si el mes es más corto (31 → 30/28)."""
    while month > 12:
        year, month = year + 1, month - 12
    while month < 1:
        year, month = year - 1, month + 12
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def months_between(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + (b.month - a.month)


def cuts_since(terms: CardTerms, corte: date, today: date) -> int:
    """Cuántos cortes nuevos han ocurrido después de `corte` hasta `today` (inclusive)."""
    if terms.ciclo is Cycle.WEEKLY:
        return max(0, (today - corte).days // 7)
    n = 0
    for m in range(1, 24):
        if day_in(corte.year, corte.month + m, corte.day) <= today:
            n += 1
        else:
            break
    return n


def last_weekly_cut(terms: CardTerms, today: date) -> date | None:
    """Último corte semanal en o antes de `today`, a partir del corte ancla."""
    if terms.corte_ancla is None:
        return None
    weeks = (today - terms.corte_ancla).days // 7
    return terms.corte_ancla + timedelta(days=7 * weeks)


def next_cut(terms: CardTerms, today: date) -> date | None:
    if terms.ciclo is Cycle.WEEKLY:
        last = last_weekly_cut(terms, today)
        if last is None:
            return None
        return last if last == today else last + timedelta(days=7)
    if not terms.dia_corte:
        return None
    for i in range(3):
        d = day_in(today.year, today.month + i, terms.dia_corte)
        if d >= today:
            return d
    return None


def next_due(terms: CardTerms, today: date) -> date | None:
    """Próxima fecha límite de pago que aún no vence."""
    if terms.ciclo is Cycle.WEEKLY:
        last = last_weekly_cut(terms, today)
        if last is None:
            return None
        due = last + timedelta(days=terms.dias_pago or 0)
        return due if due >= today else due + timedelta(days=7)
    if not terms.dia_pago:
        return None
    for i in range(3):
        d = day_in(today.year, today.month + i, terms.dia_pago)
        if d >= today:
            return d
    return None
