"""Ocurrencias de pagos e ingresos fijos (renta, colegiatura, nómina, programados)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from .cycles import day_in


class Frequency(StrEnum):
    ONCE = "unica"
    WEEKLY = "semanal"
    BIWEEKLY = "catorcenal"
    SEMIMONTHLY = "quincenal"
    MONTHLY = "mensual"
    BIMONTHLY = "bimestral"
    YEARLY = "anual"


@dataclass(frozen=True)
class Schedule:
    frecuencia: Frequency
    dia: int | None = None
    dia2: int | None = None
    desde: date | None = None
    num_pagos: int | None = None
    fecha_unica: date | None = None


def occurrences(s: Schedule, until: date) -> list[date]:
    """Fechas originales (sin ajustes) desde el inicio hasta `until`, en orden.

    `num_pagos` limita el total (ej. 6 pagos de colegiatura). El ajuste de una ocurrencia
    (aplazar, omitir, cambiar monto) se guarda aparte con la fecha original como clave.
    """
    f = s.frecuencia
    out: list[date] = []
    if f is Frequency.ONCE:
        return [s.fecha_unica] if s.fecha_unica and s.fecha_unica <= until else []
    if f in (Frequency.WEEKLY, Frequency.BIWEEKLY):
        if s.desde is None:
            return []
        step = timedelta(days=7 if f is Frequency.WEEKLY else 14)
        d = s.desde
        while d <= until and len(out) < 800:
            out.append(d)
            d += step
    else:
        start = s.desde or day_in(until.year, until.month - 15, 1)
        step = {Frequency.BIMONTHLY: 2, Frequency.YEARLY: 12}.get(f, 1)
        days = [s.dia or 15, s.dia2 or 30] if f is Frequency.SEMIMONTHLY else [s.dia or 1]
        for i in range(0, 400, step):
            month_start = day_in(start.year, start.month + i, 1)
            if (month_start.year, month_start.month) > (until.year, until.month):
                break
            for dd in days:
                d = day_in(month_start.year, month_start.month, dd)
                if (s.desde is None or d >= s.desde) and d <= until:
                    out.append(d)
        out.sort()
    return out[: s.num_pagos] if s.num_pagos else out
