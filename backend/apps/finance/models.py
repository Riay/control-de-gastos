"""Modelo de datos. Montos en DecimalField(12, 2); nunca float.

Instancia de un solo usuario (ADR-0003): las tablas no llevan dueño.
"""

from __future__ import annotations

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

MONEY = {"max_digits": 12, "decimal_places": 2}
DAY = [MinValueValidator(1), MaxValueValidator(31)]


class TimeStamped(models.Model):
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Category(TimeStamped):
    class Kind(models.TextChoices):
        EXPENSE = "gasto", "Gasto"
        INCOME = "ingreso", "Ingreso"

    nombre = models.CharField(max_length=60)
    tipo = models.CharField(max_length=10, choices=Kind.choices, default=Kind.EXPENSE)
    presupuesto_mensual = models.DecimalField(**MONEY, null=True, blank=True)

    class Meta:
        ordering = ["tipo", "nombre"]
        constraints = [models.UniqueConstraint(fields=["tipo", "nombre"], name="categoria_unica_por_tipo")]

    def __str__(self) -> str:
        return self.nombre


class Card(TimeStamped):
    """Medio de pago: tarjeta de crédito o cuenta de débito. El efectivo es `medio = NULL`."""

    class Kind(models.TextChoices):
        CREDIT = "credito", "Crédito"
        DEBIT = "debito", "Débito / cuenta"

    class Cycle(models.TextChoices):
        MONTHLY = "mensual", "Cada mes"
        WEEKLY = "semanal", "Cada semana"

    class PlanMode(models.TextChoices):
        MINIMUM = "minimo", "El mínimo"
        FIXED = "fijo", "Monto fijo"
        FULL = "total", "Todo (sin intereses)"

    nombre = models.CharField(max_length=80)
    tipo = models.CharField(max_length=10, choices=Kind.choices, default=Kind.CREDIT)
    ultimos4 = models.CharField(max_length=4, blank=True)
    activo = models.BooleanField(default=True)

    limite = models.DecimalField(**MONEY, default=0)
    saldo_inicial = models.DecimalField(**MONEY, default=0, help_text="Deuda al empezar a usar la app.")
    tasa_anual = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    anualidad = models.DecimalField(**MONEY, default=0)
    minimo_pct = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    cargo_atraso = models.DecimalField(**MONEY, null=True, blank=True)

    ciclo = models.CharField(max_length=10, choices=Cycle.choices, default=Cycle.MONTHLY)
    dia_corte = models.PositiveSmallIntegerField(null=True, blank=True, validators=DAY)
    dia_pago = models.PositiveSmallIntegerField(null=True, blank=True, validators=DAY)
    corte_ancla = models.DateField(null=True, blank=True)
    dias_pago = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(31)])

    plan_modo = models.CharField(max_length=10, choices=PlanMode.choices, default=PlanMode.MINIMUM)
    plan_monto = models.DecimalField(**MONEY, null=True, blank=True)

    class Meta:
        ordering = ["tipo", "nombre"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(ciclo="semanal") | Q(corte_ancla__isnull=False),
                name="tarjeta_semanal_requiere_corte_ancla",
            ),
        ]

    def __str__(self) -> str:
        return self.nombre


class Statement(TimeStamped):
    """Estado de cuenta de una tarjeta de crédito."""

    class Source(models.TextChoices):
        PDF = "pdf", "PDF"
        MANUAL = "manual", "Captura manual"
        LEGACY = "legacy", "Importado de la versión anterior"

    tarjeta = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="estados")
    corte = models.DateField()
    limite_pago = models.DateField()
    inmediato = models.BooleanField(default=False)
    saldo = models.DecimalField(**MONEY)
    pagado_previo = models.DecimalField(**MONEY, default=0)
    no_intereses = models.DecimalField(**MONEY)
    minimo = models.DecimalField(**MONEY)
    minimo_con_msi = models.DecimalField(**MONEY, default=0)
    tasa_anual = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    intereses = models.DecimalField(**MONEY, default=0)
    iva = models.DecimalField(**MONEY, default=0)
    comisiones = models.DecimalField(**MONEY, default=0)
    cat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    msi = models.JSONField(default=list, blank=True, help_text='[{"desc","cuota","pendiente","num","de"}]')
    origen = models.CharField(max_length=10, choices=Source.choices, default=Source.MANUAL)

    class Meta:
        ordering = ["-corte"]
        get_latest_by = "corte"
        constraints = [models.UniqueConstraint(fields=["tarjeta", "corte"], name="un_estado_por_corte")]

    def __str__(self) -> str:
        return f"{self.tarjeta} · corte {self.corte:%d/%m/%Y}"


class BankSync(TimeStamped):
    """Saldo copiado de la app del banco; corrige lo que la app no tiene registrado."""

    tarjeta = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="sincronizaciones")
    fecha = models.DateField()
    saldo = models.DecimalField(**MONEY)
    disponible = models.DecimalField(**MONEY, null=True, blank=True)
    cargos_en_proceso = models.DecimalField(**MONEY, default=0)
    no_intereses = models.DecimalField(**MONEY, null=True, blank=True)
    minimo = models.DecimalField(**MONEY, null=True, blank=True)

    class Meta:
        ordering = ["-fecha", "-creado"]
        get_latest_by = ["fecha", "creado"]

    def __str__(self) -> str:
        return f"{self.tarjeta} · {self.fecha:%d/%m/%Y}"


class Deferral(TimeStamped):
    """Pago de tarjeta aplazado. Uno activo por tarjeta."""

    tarjeta = models.OneToOneField(Card, on_delete=models.CASCADE, related_name="aplazamiento")
    fecha_original = models.DateField()
    nueva_fecha = models.DateField()
    intereses = models.DecimalField(**MONEY, default=0)
    comision = models.DecimalField(**MONEY, default=0)
    cargado = models.BooleanField(default=False, help_text="El costo ya se registró como cargo a la tarjeta.")

    def __str__(self) -> str:
        return f"{self.tarjeta} → {self.nueva_fecha:%d/%m/%Y}"


class Debt(TimeStamped):
    """Deuda sin tarjeta (préstamos personales, me deben)."""

    class Kind(models.TextChoices):
        I_OWE = "debo", "Debo"
        OWED_TO_ME = "me_deben", "Me deben"

    nombre = models.CharField(max_length=80)
    tipo = models.CharField(max_length=10, choices=Kind.choices, default=Kind.I_OWE)
    monto = models.DecimalField(**MONEY)
    nota = models.CharField(max_length=200, blank=True)

    def __str__(self) -> str:
        return self.nombre


class Goal(TimeStamped):
    nombre = models.CharField(max_length=80)
    objetivo = models.DecimalField(**MONEY)
    fecha_objetivo = models.DateField(null=True, blank=True)
    saldo_inicial = models.DecimalField(**MONEY, default=0)

    def __str__(self) -> str:
        return self.nombre


class Recurring(TimeStamped):
    """Pago o ingreso fijo / programado. Las ocurrencias se calculan, no se guardan."""

    class Kind(models.TextChoices):
        EXPENSE = "gasto", "Gasto"
        INCOME = "ingreso", "Ingreso"

    class Frequency(models.TextChoices):
        ONCE = "unica", "Una sola vez"
        WEEKLY = "semanal", "Cada semana"
        BIWEEKLY = "catorcenal", "Cada 14 días"
        SEMIMONTHLY = "quincenal", "Cada quincena"
        MONTHLY = "mensual", "Cada mes"
        BIMONTHLY = "bimestral", "Cada 2 meses"
        YEARLY = "anual", "Cada año"

    nombre = models.CharField(max_length=80)
    tipo = models.CharField(max_length=10, choices=Kind.choices, default=Kind.EXPENSE)
    monto = models.DecimalField(**MONEY)
    frecuencia = models.CharField(max_length=12, choices=Frequency.choices, default=Frequency.MONTHLY)
    dia = models.PositiveSmallIntegerField(null=True, blank=True, validators=DAY)
    dia2 = models.PositiveSmallIntegerField(null=True, blank=True, validators=DAY)
    desde = models.DateField(null=True, blank=True)
    fecha_unica = models.DateField(null=True, blank=True)
    num_pagos = models.PositiveSmallIntegerField(null=True, blank=True)
    categoria = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL)
    medio = models.ForeignKey(Card, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    activo = models.BooleanField(default=True)
    ajustes = models.JSONField(
        default=dict,
        blank=True,
        help_text='Por fecha original ISO: {"2026-12-02": {"f": "2026-12-16", "monto": 1000, "omit": false}}',
    )

    class Meta:
        ordering = ["tipo", "nombre"]

    def __str__(self) -> str:
        return self.nombre


class Movement(TimeStamped):
    class Kind(models.TextChoices):
        EXPENSE = "gasto", "Gasto"
        INCOME = "ingreso", "Ingreso"
        CARD_PAYMENT = "pago", "Pago a tarjeta"
        SAVING = "ahorro", "Ahorro"

    fecha = models.DateField()
    tipo = models.CharField(max_length=10, choices=Kind.choices)
    monto = models.DecimalField(**MONEY, validators=[MinValueValidator(0)])
    categoria = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL)
    medio = models.ForeignKey(
        Card, null=True, blank=True, on_delete=models.SET_NULL, related_name="movimientos", help_text="NULL = efectivo"
    )
    destino = models.ForeignKey(
        Card,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pagos_recibidos",
        help_text="Tarjeta pagada",
    )
    meses = models.PositiveSmallIntegerField(default=1, help_text="Meses sin intereses")
    nota = models.CharField(max_length=200, blank=True)
    programado = models.BooleanField(default=False, help_text="Aún no ocurre; no cuenta hasta marcarlo hecho.")
    recurrente = models.ForeignKey(
        Recurring, null=True, blank=True, on_delete=models.SET_NULL, related_name="movimientos"
    )
    ocurrencia = models.DateField(null=True, blank=True, help_text="Fecha original de la ocurrencia del fijo")
    deuda = models.ForeignKey(Debt, null=True, blank=True, on_delete=models.SET_NULL, related_name="movimientos")
    meta = models.ForeignKey(Goal, null=True, blank=True, on_delete=models.SET_NULL, related_name="movimientos")
    legacy_id = models.CharField(max_length=40, blank=True, db_index=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        indexes = [
            models.Index(fields=["fecha"], name="mov_fecha_idx"),
            models.Index(fields=["medio", "fecha"], name="mov_medio_fecha_idx"),
            models.Index(fields=["destino", "fecha"], name="mov_destino_fecha_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~Q(tipo="pago") | Q(destino__isnull=False), name="pago_requiere_tarjeta_destino"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.fecha:%d/%m/%Y} {self.get_tipo_display()} {self.monto}"
