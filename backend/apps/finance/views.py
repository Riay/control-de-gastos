from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework import status as http
from rest_framework import viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response

import finanzas_core as core

from . import services
from .models import BankSync, Card, Category, Debt, Deferral, Goal, Movement, Recurring, Statement
from .serializers import (
    AdjustOccurrenceSerializer,
    BankSyncSerializer,
    CardSerializer,
    CategorySerializer,
    DebtSerializer,
    DeferralSerializer,
    GoalSerializer,
    MovementSerializer,
    PayOccurrenceSerializer,
    RecurringSerializer,
    StatementSerializer,
    dataclass_data,
    fortnight_data,
)

TIENE_ABONOS = "Esa deuda ya tiene abonos. Sigue pagándola en Deudas o borra sus abonos primero."
MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


def parse_month(value: str | None) -> tuple[int, int]:
    if not value:
        t = services.today()
        return t.year, t.month
    m = MONTH_RE.match(value)
    if not m:
        raise ValidationError({"mes": "Usa el formato AAAA-MM."})
    return int(m[1]), int(m[2])


def parse_date(value: str | None, field: str) -> date:
    try:
        return date.fromisoformat(value or "")
    except ValueError as exc:
        raise ValidationError({field: "Usa el formato AAAA-MM-DD."}) from exc


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = None


class CardViewSet(viewsets.ModelViewSet):
    """Tarjetas y cuentas. Cada tarjeta de crédito trae su `estado` calculado."""

    queryset = Card.objects.all()
    serializer_class = CardSerializer
    pagination_class = None

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        if self.action in ("list", "retrieve"):
            cards = (
                [self.get_object()] if self.action == "retrieve" else list(self.filter_queryset(self.get_queryset()))
            )
            ctx["statuses"] = services.statuses_for(cards)
        return ctx

    @action(detail=True, methods=["get"], url_path="cotizar-aplazamiento")
    def deferral_quote(self, request: Request, pk=None) -> Response:
        """?fecha_original=AAAA-MM-DD&nueva_fecha=AAAA-MM-DD[&comision=123.45]"""
        card = self.get_object()
        status = services.statuses_for([card]).get(card.id)
        if status is None:
            raise ValidationError({"tarjeta": "Solo aplica a tarjetas de crédito."})
        original = parse_date(request.query_params.get("fecha_original"), "fecha_original")
        nueva = parse_date(request.query_params.get("nueva_fecha"), "nueva_fecha")
        if nueva <= original:
            raise ValidationError({"nueva_fecha": "Elige una fecha posterior a la original."})
        com = request.query_params.get("comision")
        falta = status.minimo if status.minimo > 0 else status.para_no_intereses
        quote = core.quote_deferral(
            services.terms_for(card), status, original, nueva, falta, comision=core.D(com) if com else None
        )
        return Response(dataclass_data(quote))

    @action(detail=True, methods=["put", "delete"], url_path="aplazamiento")
    def deferral(self, request: Request, pk=None) -> Response:
        """PUT: aplaza el pago (reemplaza el aplazamiento anterior). DELETE: lo quita."""
        card = self.get_object()
        if request.method == "DELETE":
            Deferral.objects.filter(tarjeta=card).delete()
            return Response(status=http.HTTP_204_NO_CONTENT)
        ser = DeferralSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj, _ = Deferral.objects.update_or_create(tarjeta=card, defaults={**ser.validated_data, "cargado": False})
        return Response(DeferralSerializer(obj).data)


class StatementViewSet(viewsets.ModelViewSet):
    """Estados de cuenta. Capturar uno con un corte que ya existe lo actualiza (200) en vez de duplicarlo."""

    serializer_class = StatementSerializer

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        existing = Statement.objects.filter(tarjeta=d["tarjeta"], corte=d["corte"]).first()
        if existing is None:
            self.perform_create(ser)
            return Response(ser.data, status=http.HTTP_201_CREATED)
        ser = self.get_serializer(existing, data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data, status=http.HTTP_200_OK)

    def get_queryset(self):
        qs = Statement.objects.select_related("tarjeta")
        if tarjeta := self.request.query_params.get("tarjeta"):
            qs = qs.filter(tarjeta_id=tarjeta)
        return qs


class BankSyncViewSet(viewsets.ModelViewSet):
    serializer_class = BankSyncSerializer

    def get_queryset(self):
        qs = BankSync.objects.all()
        if tarjeta := self.request.query_params.get("tarjeta"):
            qs = qs.filter(tarjeta_id=tarjeta)
        return qs


class MovementViewSet(viewsets.ModelViewSet):
    """Filtros: ?mes=AAAA-MM &medio=<id|efectivo> &tipo=gasto|ingreso|pago|ahorro
    &destino=<id> &despues_de=AAAA-MM-DD."""

    serializer_class = MovementSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        mov = serializer.save()
        if mov.tipo == Movement.Kind.CARD_PAYMENT and not mov.programado:
            services.charge_deferral_cost(mov.destino, mov.fecha)

    def get_queryset(self):
        qs = Movement.objects.select_related("categoria", "medio")
        p = self.request.query_params
        if p.get("mes"):
            y, m = parse_month(p["mes"])
            qs = qs.filter(fecha__year=y, fecha__month=m)
        if medio := p.get("medio"):
            qs = qs.filter(medio__isnull=True) if medio == "efectivo" else qs.filter(medio_id=medio)
        if tipo := p.get("tipo"):
            qs = qs.filter(tipo=tipo)
        if destino := p.get("destino"):
            qs = qs.filter(destino_id=destino)
        if desde := p.get("despues_de"):
            qs = qs.filter(fecha__gt=parse_date(desde, "despues_de"))
        return qs


class RecurringViewSet(viewsets.ModelViewSet):
    """Fijos y programados. Las ocurrencias se calculan; pagar una crea un movimiento ligado."""

    queryset = Recurring.objects.select_related("categoria", "medio")
    serializer_class = RecurringSerializer
    pagination_class = None

    @action(detail=True, methods=["post"])
    def pagar(self, request: Request, pk=None) -> Response:
        """Paga o abona una ocurrencia. Sin `monto` paga lo que falta."""
        rec = self.get_object()
        ser = PayOccurrenceSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        occ = d["ocurrencia"]
        pagado = sum(Movement.objects.filter(recurrente=rec, ocurrencia=occ).values_list("monto", flat=True), core.D(0))
        aj = (rec.ajustes or {}).get(occ.isoformat(), {})
        objetivo = core.D(aj["monto"]) if aj.get("monto") not in (None, "") else rec.monto
        monto = d.get("monto") or objetivo - pagado
        if monto <= 0:
            raise ValidationError({"monto": "Esta ocurrencia ya está pagada."})
        mov = Movement.objects.create(
            fecha=d.get("fecha") or services.today(),
            tipo=rec.tipo,
            monto=monto,
            categoria=rec.categoria,
            medio=d.get("medio", rec.medio),
            nota=rec.nombre,
            recurrente=rec,
            ocurrencia=occ,
        )
        return Response(MovementSerializer(mov).data, status=http.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def ajustar(self, request: Request, pk=None) -> Response:
        """Cambia solo una ocurrencia: aplazar, omitir, otro monto o restaurar."""
        rec = self.get_object()
        ser = AdjustOccurrenceSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        key = d["ocurrencia"].isoformat()
        ajustes = dict(rec.ajustes or {})
        aj = dict(ajustes.get(key, {}))
        if d["accion"] == "restaurar":
            if deuda_id := aj.get("deuda"):
                debt = Debt.objects.filter(pk=deuda_id).first()
                if debt and debt.movimientos.exists():
                    raise ValidationError({"ocurrencia": TIENE_ABONOS})
                if debt:
                    debt.delete()
            ajustes.pop(key, None)
        else:
            if d["accion"] == "aplazar":
                aj["f"] = d["fecha"].isoformat()
            elif d["accion"] == "omitir":
                aj["omit"] = True
            else:
                aj["monto"] = str(d["monto"])
            ajustes[key] = aj
        rec.ajustes = ajustes
        rec.save(update_fields=["ajustes", "actualizado"])
        return Response(RecurringSerializer(rec).data)

    @action(detail=True, methods=["post"], url_path="pasar-a-deuda")
    @transaction.atomic
    def to_debt(self, request: Request, pk=None) -> Response:
        """Saca lo que falta de una ocurrencia de la agenda y lo convierte en una deuda sin fecha."""
        rec = self.get_object()
        ser = PayOccurrenceSerializer(data={"ocurrencia": request.data.get("ocurrencia")})
        ser.is_valid(raise_exception=True)
        occ = ser.validated_data["ocurrencia"]
        key = occ.isoformat()
        ajustes = dict(rec.ajustes or {})
        aj = dict(ajustes.get(key, {}))
        if aj.get("deuda"):
            raise ValidationError({"ocurrencia": "Esta fecha ya se pasó a deudas."})
        pagado = sum(Movement.objects.filter(recurrente=rec, ocurrencia=occ).values_list("monto", flat=True), core.D(0))
        objetivo = core.D(aj["monto"]) if aj.get("monto") not in (None, "") else rec.monto
        falta = objetivo - pagado
        if falta <= 0:
            raise ValidationError({"ocurrencia": "Esta ocurrencia ya está pagada."})
        debt = Debt.objects.create(
            nombre=f"{rec.nombre} ({occ:%d/%m/%Y})"[:80],
            tipo=Debt.Kind.OWED_TO_ME if rec.tipo == Recurring.Kind.INCOME else Debt.Kind.I_OWE,
            monto=falta,
            nota="Pasada desde la agenda",
        )
        aj["deuda"] = debt.id
        ajustes[key] = aj
        rec.ajustes = ajustes
        rec.save(update_fields=["ajustes", "actualizado"])
        return Response(DebtSerializer(debt).data, status=http.HTTP_201_CREATED)


class DebtViewSet(viewsets.ModelViewSet):
    """Deudas sin fecha (préstamos personales). `abonado` suma sus movimientos ya hechos."""

    serializer_class = DebtSerializer
    pagination_class = None

    def get_queryset(self):
        return Debt.objects.annotate(
            abonado=Coalesce(
                Sum("movimientos__monto", filter=Q(movimientos__programado=False)),
                Value(Decimal("0")),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )
        ).order_by("tipo", "nombre")


class GoalViewSet(viewsets.ModelViewSet):
    queryset = Goal.objects.all()
    serializer_class = GoalSerializer
    pagination_class = None


@api_view(["GET"])
def agenda(request: Request) -> Response:
    """Agenda por quincena. ?mes=AAAA-MM (por defecto el actual)."""
    y, m = parse_month(request.query_params.get("mes"))
    q1, q2 = services.agenda(y, m)
    return Response({"mes": f"{y:04d}-{m:02d}", "quincenas": [fortnight_data(q1), fortnight_data(q2)]})


@api_view(["GET"])
def payoff_plan(request: Request) -> Response:
    """Plan de deudas. ?monto=6000&estrategia=avalancha|bola_de_nieve (monto por defecto: el sugerido)."""
    raw = request.query_params.get("monto")
    try:
        monto = core.D(raw) if raw else None
    except InvalidOperation as exc:
        raise ValidationError({"monto": "Escribe un monto válido."}) from exc
    if monto is not None and monto < 0:
        raise ValidationError({"monto": "El monto no puede ser negativo."})
    try:
        estrategia = core.Strategy(request.query_params.get("estrategia") or core.Strategy.AVALANCHE)
    except ValueError as exc:
        raise ValidationError({"estrategia": "Usa avalancha o bola_de_nieve."}) from exc
    plan = services.payoff_plan(monto, estrategia)
    return Response(
        {
            "deudas": [dataclass_data(d) for d in plan["deudas"]],
            "minimos": str(plan["minimos"]),
            "sugerido": str(plan["sugerido"]),
            "presupuesto": str(plan["presupuesto"]),
            "estrategia": plan["estrategia"].value,
            "resultados": {k.value: dataclass_data(v) for k, v in plan["resultados"].items()},
        }
    )


@api_view(["GET"])
def summary(request: Request) -> Response:
    """Resumen del mes en base a efectivo. ?mes=AAAA-MM (por defecto el actual)."""
    y, m = parse_month(request.query_params.get("mes"))
    s = services.month_summary(y, m)
    data = dataclass_data(s)
    data["por_categoria"] = {k: str(v) for k, v in s.por_categoria.items()}
    data["mes"] = f"{y:04d}-{m:02d}"
    return Response(data)
