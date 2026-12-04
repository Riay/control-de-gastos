from __future__ import annotations

import re
from datetime import date

from rest_framework import viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response

import finanzas_core as core

from . import services
from .models import BankSync, Card, Category, Debt, Goal, Movement, Recurring, Statement
from .serializers import (
    BankSyncSerializer,
    CardSerializer,
    CategorySerializer,
    DebtSerializer,
    GoalSerializer,
    MovementSerializer,
    RecurringSerializer,
    StatementSerializer,
    dataclass_data,
)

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


class StatementViewSet(viewsets.ModelViewSet):
    serializer_class = StatementSerializer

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
    """Filtros: ?mes=AAAA-MM &medio=<id|efectivo> &tipo=gasto|ingreso|pago|ahorro."""

    serializer_class = MovementSerializer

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
        return qs


class RecurringViewSet(viewsets.ModelViewSet):
    queryset = Recurring.objects.select_related("categoria", "medio")
    serializer_class = RecurringSerializer
    pagination_class = None


class DebtViewSet(viewsets.ModelViewSet):
    queryset = Debt.objects.all()
    serializer_class = DebtSerializer
    pagination_class = None


class GoalViewSet(viewsets.ModelViewSet):
    queryset = Goal.objects.all()
    serializer_class = GoalSerializer
    pagination_class = None


@api_view(["GET"])
def summary(request: Request) -> Response:
    """Resumen del mes en base a efectivo. ?mes=AAAA-MM (por defecto el actual)."""
    y, m = parse_month(request.query_params.get("mes"))
    s = services.month_summary(y, m)
    data = dataclass_data(s)
    data["por_categoria"] = {k: str(v) for k, v in s.por_categoria.items()}
    data["mes"] = f"{y:04d}-{m:02d}"
    return Response(data)
