"""Carga datos ficticios para la instancia de demostración.

Uso:
    python manage.py cargar_demo              # borra todo y carga la demo
    python manage.py cargar_demo --si-vacio   # solo si todavía no existe el usuario demo
    python manage.py cargar_demo --programar  # carga si hace falta y restaura cada noche (servicio demo-reset)

Solo corre con DEMO_MODE=true (o --forzar), para no borrar nunca una instancia real.
Las fechas se calculan a partir de hoy, así la agenda y los estados de cuenta siempre se ven vigentes.
"""

from __future__ import annotations

import calendar
import time
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from .importar_respaldo import Command as Importer
from .importar_respaldo import wipe

HORA_RESTAURACION = 3  # 03:00 hora local (TZ del contenedor)


def add_months(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def on_day(year: int, month: int, day: int) -> date:
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def last_cut(hoy: date, dia: int) -> date:
    """Último corte en el día `dia` que ya pasó (o es hoy)."""
    este = on_day(hoy.year, hoy.month, dia)
    if este <= hoy:
        return este
    prev = add_months(hoy.replace(day=1), -1)
    return on_day(prev.year, prev.month, dia)


def demo_data(hoy: date) -> tuple[dict, dict]:
    """Respaldo en el formato de la versión 0, con fechas relativas a `hoy`."""
    meses = [add_months(hoy.replace(day=1), -1), hoy.replace(day=1)]
    desde = add_months(hoy.replace(day=1), -2).isoformat()

    corte_bbva = last_cut(hoy, 5)
    corte_nu = last_cut(hoy, 18)
    cards = [
        {"id": "deb", "nombre": "Nómina Banorte", "tipo": "debito", "ult4": "4821", "saldoIni": "8500"},
        {
            "id": "bbva", "nombre": "BBVA Azul", "tipo": "credito", "ult4": "1093", "limite": "35000",
            "tasa": "52", "corte": 5, "pago": 25, "plan": {"modo": "fijo", "monto": "4000"},
            "edos": [{
                "corte": corte_bbva.isoformat(), "limite": (corte_bbva + timedelta(days=20)).isoformat(),
                "saldo": "18450.30", "noInt": "18450.30", "min": "1120.00", "minM": "2370.00",
                "msi": [{"desc": "Laptop", "fecha": add_months(corte_bbva, -5).isoformat(), "cuota": "1250.00",
                         "pendiente": "7500.00", "num": 7, "de": 12}],
            }],
        },
        {
            "id": "nu", "nombre": "Nu", "tipo": "credito", "ult4": "7730", "limite": "15000", "tasa": "60",
            "corte": 18, "pago": 8, "plan": {"modo": "total"},
            "edos": [{
                "corte": corte_nu.isoformat(), "limite": (corte_nu + timedelta(days=20)).isoformat(),
                "saldo": "6230.75", "noInt": "6230.75", "min": "410.00",
            }],
        },
    ]  # fmt: skip

    fijos = [
        # id, nombre, tipo, monto, frecuencia, día, día 2, categoría, medio
        ("nomina", "Nómina", "ingreso", "14500", "quincenal", 15, 30, "Nómina", "deb"),
        ("renta", "Renta", "gasto", "9500", "mensual", 1, None, "Vivienda", "deb"),
        ("cole", "Colegiatura", "gasto", "3800", "mensual", 5, None, "Escuela", "deb"),
        ("inter", "Internet y TV", "gasto", "649", "mensual", 10, None, "Servicios", "bbva"),
        ("cel", "Celular", "gasto", "399", "mensual", 12, None, "Servicios", "nu"),
        ("gym", "Gimnasio", "gasto", "590", "mensual", 20, None, "Salud", "bbva"),
        ("spot", "Streaming", "gasto", "229", "mensual", 22, None, "Entretenimiento", "nu"),
    ]
    rec = [
        {"id": i, "nombre": n, "tipo": t, "monto": m, "frec": f, "dia": d1, "dia2": d2, "desde": desde,
         "cat": c, "medio": medio}
        for i, n, t, m, f, d1, d2, c, medio in fijos
    ]  # fmt: skip

    months: dict[str, list[dict]] = {}
    n = 0

    def mov(f: date, t: str, monto: str, **extra) -> None:
        nonlocal n
        if f > hoy:
            return
        n += 1
        months.setdefault(f.strftime("%Y-%m"), []).append(
            {"id": f"demo{n}", "f": f.isoformat(), "t": t, "monto": monto, **extra}
        )

    # Fijos ya cobrados o pagados en el mes pasado y en lo que va del mes.
    for mes in meses:
        for i, _n, t, m, _f, d1, d2, c, medio in fijos:
            for d in (d1, d2) if d2 else (d1,):
                f = on_day(mes.year, mes.month, d)
                mov(f, t, m, cat=c, medio=medio, rec=i, recK=f.isoformat())

    # Gastos variables: (días atrás, categoría, monto, medio, nota).
    variables = [
        (1, "Súper", "1284.50", "bbva", "Despensa semanal"),
        (2, "Comida", "186.00", "deb", "Comida en la oficina"),
        (4, "Transporte", "520.00", "nu", "Gasolina"),
        (6, "Entretenimiento", "380.00", "bbva", "Cine"),
        (8, "Súper", "1102.30", "bbva", "Despensa semanal"),
        (9, "Comida", "245.00", "nu", "Tacos con amigos"),
        (12, "Salud", "640.00", "deb", "Farmacia"),
        (15, "Súper", "1350.90", "bbva", "Despensa semanal"),
        (17, "Ropa", "899.00", "nu", "Tenis para Mateo"),
        (19, "Transporte", "480.00", "nu", "Gasolina"),
        (22, "Súper", "1195.40", "bbva", "Despensa semanal"),
        (25, "Comida", "310.00", "deb", "Cena de cumpleaños"),
        (29, "Súper", "1240.00", "bbva", "Despensa semanal"),
        (33, "Transporte", "500.00", "nu", "Gasolina"),
        (38, "Entretenimiento", "450.00", "bbva", "Concierto"),
        (43, "Súper", "1310.75", "bbva", "Despensa semanal"),
    ]
    for dias, cat, monto, medio, nota in variables:
        mov(hoy - timedelta(days=dias), "gasto", monto, cat=cat, medio=medio, nota=nota)

    mov(hoy - timedelta(days=11), "ingreso", "3200", cat="Freelance", medio="deb", nota="Diseño de logotipo")
    mov(hoy - timedelta(days=24), "pago", "4000", medio="deb", dest="bbva", nota="Pago a BBVA")
    mov(hoy - timedelta(days=21), "pago", "5180", medio="deb", dest="nu", nota="Pago total Nu")
    mov(hoy - timedelta(days=14), "ahorro", "2000", medio="deb", meta="espana", nota="Apartado quincenal")
    mov(hoy - timedelta(days=29), "ahorro", "2000", medio="deb", meta="espana", nota="Apartado quincenal")
    mov(hoy - timedelta(days=7), "gasto", "1000", cat="Deudas", medio="deb", deu="hermano", nota="Abono a Raúl")

    cfg = {
        "cats": ["Súper", "Comida", "Transporte", "Vivienda", "Servicios", "Escuela", "Salud",
                 "Entretenimiento", "Ropa", "Deudas"],
        "catsIng": ["Nómina", "Freelance"],
        "presu": {"Súper": "5000", "Comida": "2500", "Transporte": "2000", "Entretenimiento": "1200"},
        "cards": cards,
        "deudas": [
            {"id": "hermano", "nombre": "Préstamo de Raúl", "tipo": "debo", "monto": "6000",
             "nota": "Sin fecha, abonos cuando se pueda"},
            {"id": "luis", "nombre": "Luis (boletos)", "tipo": "meDeben", "monto": "1500"},
        ],
        "metas": [
            {"id": "espana", "nombre": "Viaje a España", "monto": "120000",
             "fecha": add_months(hoy, 18).isoformat(), "inicial": "32000"},
        ],
        "rec": rec,
    }  # fmt: skip
    return cfg, months


class Command(BaseCommand):
    help = "Carga datos ficticios para la demo (solo con DEMO_MODE=true)."

    def add_arguments(self, parser):
        parser.add_argument("--si-vacio", action="store_true", help="Solo carga si aún no existe el usuario demo.")
        parser.add_argument("--programar", action="store_true", help="Carga si hace falta y restaura cada noche.")
        parser.add_argument("--forzar", action="store_true", help="Permite correr sin DEMO_MODE (pruebas).")

    def handle(self, *args, si_vacio: bool, programar: bool, forzar: bool, **opts):
        if not (settings.DEMO_MODE or forzar):
            raise CommandError("Este comando borra todos los datos. Solo corre con DEMO_MODE=true.")
        User = get_user_model()
        if not (si_vacio or programar) or not User.objects.filter(username=settings.DEMO_USERNAME).exists():
            self.load()
        else:
            # Los datos se quedan, pero DEMO_PASSWORD pudo cambiar en .env: se aplica de inmediato.
            self.sync_user()
            self.stdout.write("La demo ya tiene datos; solo se actualizó la contraseña del usuario demo.")
        if programar:  # pragma: no cover - ciclo infinito del servicio demo-reset
            self.loop()

    def load(self) -> None:
        cfg, months = demo_data(timezone.localdate())
        with transaction.atomic():
            wipe()
            Importer(stdout=self.stdout, stderr=self.stderr)._import(cfg, months)
            self.sync_user()
        self.stdout.write(self.style.SUCCESS(f"Demo cargada ({timezone.localtime():%Y-%m-%d %H:%M})."))

    def sync_user(self) -> None:
        user, _ = get_user_model().objects.get_or_create(username=settings.DEMO_USERNAME)
        user.is_staff = user.is_superuser = False
        if settings.DEMO_PASSWORD:
            user.set_password(settings.DEMO_PASSWORD)
        else:  # sin contraseña: solo se entra con liga de invitación
            user.set_unusable_password()
        user.save()

    def loop(self) -> None:  # pragma: no cover - ciclo infinito del servicio demo-reset
        while True:
            now = timezone.localtime()
            nxt = now.replace(hour=HORA_RESTAURACION, minute=0, second=0, microsecond=0)
            if nxt <= now:
                nxt += timedelta(days=1)
            self.stdout.write(f"Siguiente restauración: {nxt:%Y-%m-%d %H:%M}")
            self.stdout.flush()
            time.sleep((nxt - now).total_seconds())
            try:
                self.load()
            except Exception as exc:  # el servicio sigue y reintenta la noche siguiente
                self.stderr.write(f"No se pudo restaurar la demo: {exc}")
