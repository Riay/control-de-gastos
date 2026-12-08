"""Importa el respaldo JSON exportado desde la versión 0 (artifact "Mis finanzas").

Uso:
    python manage.py importar_respaldo respaldo.json [--reemplazar] [--simular]

El archivo tiene la forma {"cfg": {...}, "months": {"2026-12": [movimientos]}}.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.finance.models import BankSync, Card, Category, Debt, Deferral, Goal, Movement, Recurring, Statement


def money(v, default="0") -> Decimal:
    try:
        return Decimal(str(v if v not in (None, "") else default)).quantize(Decimal("0.01"))
    except InvalidOperation:
        return Decimal(default)


def opt_money(v) -> Decimal | None:
    return None if v in (None, "") else money(v)


def iso(v) -> date | None:
    try:
        return date.fromisoformat(v) if v else None
    except (TypeError, ValueError):
        return None


def day(v) -> int | None:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if 1 <= n <= 31 else None


# Orden de borrado: primero lo que depende de otras tablas.
WIPE_ORDER = (Movement, Deferral, BankSync, Statement, Recurring, Card, Category, Debt, Goal)


def wipe() -> None:
    for model in WIPE_ORDER:
        model.objects.all().delete()


class Simulated(Exception):
    pass


class Command(BaseCommand):
    help = "Importa el respaldo JSON de la versión anterior (artifact)."

    def add_arguments(self, parser):
        parser.add_argument("archivo", type=Path)
        parser.add_argument("--reemplazar", action="store_true", help="Borra los datos actuales antes de importar.")
        parser.add_argument("--simular", action="store_true", help="Valida y cuenta sin guardar nada.")

    def handle(self, *args, archivo: Path, reemplazar: bool, simular: bool, **opts):
        try:
            data = json.loads(archivo.read_text(encoding="utf-8"))
            cfg, months = data["cfg"], data.get("months", {})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise CommandError(f"No pude leer el respaldo: {exc}") from exc

        if not reemplazar and (Card.objects.exists() or Movement.objects.exists()):
            raise CommandError("Ya hay datos. Usa --reemplazar para borrarlos e importar de nuevo.")

        try:
            with transaction.atomic():
                if reemplazar:
                    wipe()
                counts = self._import(cfg, months)
                if simular:
                    raise Simulated
        except Simulated:
            self.stdout.write(self.style.WARNING("Simulación: no se guardó nada."))
        for k, v in counts.items():
            self.stdout.write(f"  {k}: {v}")
        self.stdout.write(self.style.SUCCESS("Importación terminada."))

    def _import(self, cfg: dict, months: dict) -> dict[str, int]:
        cats: dict[tuple[str, str], Category] = {}

        def cat(nombre: str | None, tipo: str) -> Category | None:
            if not nombre:
                return None
            key = (tipo, nombre)
            if key not in cats:
                cats[key], _ = Category.objects.get_or_create(nombre=nombre[:60], tipo=tipo)
            return cats[key]

        for n in cfg.get("cats", []):
            cat(n, "gasto")
        for n in cfg.get("catsIng", []):
            cat(n, "ingreso")
        for n, v in (cfg.get("presu") or {}).items():
            if c := cat(n, "gasto"):
                c.presupuesto_mensual = opt_money(v)
                c.save(update_fields=["presupuesto_mensual"])

        cards: dict[str, Card] = {}
        n_edos = 0
        for c in cfg.get("cards", []):
            credit = c.get("tipo") == "credito"
            weekly = credit and c.get("ciclo") == "semanal" and iso(c.get("corteF"))
            plan = c.get("plan") or {}
            card = Card.objects.create(
                nombre=(c.get("nombre") or "Tarjeta")[:80],
                tipo=Card.Kind.CREDIT if credit else Card.Kind.DEBIT,
                ultimos4=str(c.get("ult4") or "")[:4],
                limite=money(c.get("limite")),
                saldo_inicial=money(c.get("saldoIni")),
                tasa_anual=money(c.get("tasa")),
                anualidad=money(c.get("anual")),
                minimo_pct=opt_money(c.get("minPct")),
                cargo_atraso=opt_money(c.get("comAtraso")),
                ciclo=Card.Cycle.WEEKLY if weekly else Card.Cycle.MONTHLY,
                dia_corte=day(c.get("corte")),
                dia_pago=day(c.get("pago")),
                corte_ancla=iso(c.get("corteF")) if weekly else None,
                dias_pago=int(c["diasPago"]) if weekly and c.get("diasPago") not in (None, "") else None,
                plan_modo={"fijo": "fijo", "total": "total"}.get(plan.get("modo"), "minimo"),
                plan_monto=opt_money(plan.get("monto")),
            )
            cards[c["id"]] = card
            for e in c.get("edos") or []:
                if not (iso(e.get("corte")) and iso(e.get("limite"))):
                    continue
                Statement.objects.update_or_create(
                    tarjeta=card,
                    corte=iso(e["corte"]),
                    defaults={
                        "limite_pago": iso(e["limite"]),
                        "inmediato": bool(e.get("inmediato")),
                        "saldo": money(e.get("saldo")),
                        "pagado_previo": money(e.get("pag")),
                        "no_intereses": money(e.get("noInt")),
                        "minimo": money(e.get("min")),
                        "minimo_con_msi": money(e.get("minM")),
                        "tasa_anual": opt_money(e.get("tasa")),
                        "intereses": money(e.get("int")),
                        "iva": money(e.get("iva")),
                        "comisiones": money(e.get("com")),
                        "cat": opt_money(e.get("cat")),
                        "msi": [
                            {k: m.get(k) for k in ("desc", "fecha", "cuota", "pendiente", "num", "de")}
                            for m in e.get("msi") or []
                        ],
                        "origen": Statement.Source.LEGACY,
                    },
                )
                n_edos += 1
            if (s := c.get("sync")) and iso(s.get("f")):
                BankSync.objects.create(
                    tarjeta=card,
                    fecha=iso(s["f"]),
                    saldo=money(s.get("saldo")),
                    disponible=opt_money(s.get("disp")),
                    cargos_en_proceso=money(s.get("pend")),
                    no_intereses=opt_money(s.get("noInt")),
                    minimo=opt_money(s.get("min")),
                )
            if (a := c.get("aplaz")) and iso(a.get("f")):
                Deferral.objects.create(
                    tarjeta=card,
                    fecha_original=iso(str(a.get("from") or "").removeprefix("inm:")) or iso(a["f"]),
                    nueva_fecha=iso(a["f"]),
                    intereses=money(a.get("int")),
                    comision=money(a.get("com")),
                    cargado=bool(a.get("cargado")),
                )
            if c.get("conv"):
                self.stdout.write(
                    self.style.WARNING(f"  {card.nombre}: el convenio de liquidación se importa en v0.3.")
                )

        debts = {
            d["id"]: Debt.objects.create(
                nombre=(d.get("nombre") or "Deuda")[:80],
                tipo=Debt.Kind.OWED_TO_ME if d.get("tipo") == "meDeben" else Debt.Kind.I_OWE,
                monto=money(d.get("monto")),
                nota=(d.get("nota") or "")[:200],
            )
            for d in cfg.get("deudas", [])
            if d.get("id")
        }
        goals = {
            m["id"]: Goal.objects.create(
                nombre=(m.get("nombre") or "Meta")[:80],
                objetivo=money(m.get("monto")),
                fecha_objetivo=iso(m.get("fecha")),
                saldo_inicial=money(m.get("inicial")),
            )
            for m in cfg.get("metas", [])
            if m.get("id")
        }

        recs: dict[str, Recurring] = {}
        for r in cfg.get("rec", []):
            tipo = "ingreso" if r.get("tipo") == "ingreso" else "gasto"
            recs[r["id"]] = Recurring.objects.create(
                nombre=(r.get("nombre") or "Fijo")[:80],
                tipo=tipo,
                monto=money(r.get("monto")),
                frecuencia=r.get("frec") or "mensual",
                dia=day(r.get("dia")),
                dia2=day(r.get("dia2")),
                desde=iso(r.get("desde")),
                fecha_unica=iso(r.get("fecha")),
                num_pagos=int(r["pagos"]) if str(r.get("pagos") or "").isdigit() and int(r["pagos"]) > 0 else None,
                categoria=cat(r.get("cat"), tipo),
                medio=cards.get(r.get("medio")),
                activo=r.get("activo") != "no",
                ajustes=r.get("aj") or {},
            )

        movs = []
        hoy = timezone.localdate()
        for items in months.values():
            for v in items:
                f = iso(v.get("f"))
                tipo = v.get("t")
                if not f or tipo not in ("gasto", "ingreso", "pago", "ahorro"):
                    continue
                if tipo == "pago" and v.get("dest") not in cards:
                    continue
                movs.append(
                    Movement(
                        fecha=f,
                        tipo=tipo,
                        monto=money(v.get("monto")),
                        categoria=cat(v.get("cat"), "ingreso" if tipo == "ingreso" else "gasto")
                        if tipo in ("gasto", "ingreso")
                        else None,
                        medio=cards.get(v.get("medio")),
                        destino=cards.get(v.get("dest")),
                        meses=max(1, int(v.get("msi") or 1)),
                        nota=(v.get("nota") or "")[:200],
                        programado=bool(v.get("pend")) or (not v.get("rec") and f > hoy),
                        recurrente=recs.get(v.get("rec")),
                        ocurrencia=iso(v.get("recK")),
                        deuda=debts.get(v.get("deu")),
                        meta=goals.get(v.get("meta")),
                        legacy_id=str(v.get("id") or "")[:40],
                    )
                )
        Movement.objects.bulk_create(movs, batch_size=500)
        return {
            "categorías": Category.objects.count(),
            "tarjetas y cuentas": len(cards),
            "estados de cuenta": n_edos,
            "fijos": len(recs),
            "deudas": len(debts),
            "metas": len(goals),
            "movimientos": len(movs),
        }
