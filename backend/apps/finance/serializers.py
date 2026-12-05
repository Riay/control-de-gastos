from __future__ import annotations

from dataclasses import asdict
from datetime import date
from decimal import Decimal

from rest_framework import serializers

from .models import BankSync, Card, Category, Debt, Deferral, Goal, Movement, Recurring, Statement


def _json(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    return value


def _deep(value):
    if isinstance(value, dict):
        return {str(_json(k)): _deep(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_deep(v) for v in value]
    return _json(value)


def dataclass_data(obj) -> dict:
    """Serializa un dataclass del dominio: Decimal → str (sin pérdida), date → ISO."""
    return _deep(asdict(obj))


def occurrence_data(o) -> dict:
    return {
        **dataclass_data(o),
        "falta": str(o.falta),
        "hecho": o.hecho,
        "parcial": o.parcial,
        "aplazada": o.aplazada,
        "en_deuda": bool(o.deuda_id),
    }


def fortnight_data(f) -> dict:
    data = dataclass_data(f)
    data["ocurrencias"] = [occurrence_data(o) for o in f.ocurrencias]
    return data


class PayOccurrenceSerializer(serializers.Serializer):
    ocurrencia = serializers.DateField()
    monto = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"), required=False)
    fecha = serializers.DateField(required=False)
    medio = serializers.PrimaryKeyRelatedField(queryset=Card.objects.all(), required=False, allow_null=True)


class AdjustOccurrenceSerializer(serializers.Serializer):
    ACCIONES = ("aplazar", "omitir", "monto", "restaurar")
    ocurrencia = serializers.DateField()
    accion = serializers.ChoiceField(choices=ACCIONES)
    fecha = serializers.DateField(required=False)
    monto = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), required=False)

    def validate(self, attrs):
        if attrs["accion"] == "aplazar" and not attrs.get("fecha"):
            raise serializers.ValidationError({"fecha": "Elige la nueva fecha."})
        if attrs["accion"] == "monto" and attrs.get("monto") is None:
            raise serializers.ValidationError({"monto": "Escribe el monto de esta vez."})
        return attrs


class DeferralSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deferral
        fields = ["fecha_original", "nueva_fecha", "intereses", "comision", "cargado"]
        read_only_fields = ["cargado"]

    def validate(self, attrs):
        if attrs["nueva_fecha"] <= attrs["fecha_original"]:
            raise serializers.ValidationError({"nueva_fecha": "Elige una fecha posterior a la original."})
        return attrs


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "nombre", "tipo", "presupuesto_mensual"]


class CardSerializer(serializers.ModelSerializer):
    estado = serializers.SerializerMethodField()

    class Meta:
        model = Card
        fields = [
            "id", "nombre", "tipo", "ultimos4", "activo", "limite", "saldo_inicial", "tasa_anual", "anualidad",
            "minimo_pct", "cargo_atraso", "ciclo", "dia_corte", "dia_pago", "corte_ancla", "dias_pago",
            "plan_modo", "plan_monto", "estado",
        ]  # fmt: skip

    def get_estado(self, obj: Card):
        status = self.context.get("statuses", {}).get(obj.id)
        return dataclass_data(status) if status else None

    def validate(self, attrs):
        merged = {
            **({f: getattr(self.instance, f) for f in self.Meta.fields if f != "estado"} if self.instance else {}),
            **attrs,
        }
        if merged.get("tipo") == Card.Kind.CREDIT:
            if merged.get("ciclo") == Card.Cycle.WEEKLY:
                if not merged.get("corte_ancla"):
                    raise serializers.ValidationError({"corte_ancla": "Pon la fecha de tu último corte."})
                if merged.get("dias_pago") is None:
                    raise serializers.ValidationError(
                        {"dias_pago": "Pon cuántos días tienes para pagar después del corte."}
                    )
            if merged.get("plan_modo") == Card.PlanMode.FIXED and not merged.get("plan_monto"):
                raise serializers.ValidationError({"plan_monto": "Escribe el monto del plan."})
        return attrs


class StatementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Statement
        exclude = ["creado", "actualizado"]
        # Un estado por tarjeta y corte: capturarlo otra vez lo reemplaza (ver StatementViewSet.create),
        # así que no se valida como duplicado.
        validators = []

    def validate(self, attrs):
        saldo = attrs.get("saldo", getattr(self.instance, "saldo", 0))
        pagado = attrs.get("pagado_previo", getattr(self.instance, "pagado_previo", 0))
        if pagado and pagado > saldo:
            raise serializers.ValidationError({"pagado_previo": "Lo ya pagado no puede ser mayor que el saldo."})
        corte, limite = attrs.get("corte"), attrs.get("limite_pago")
        if corte and limite and limite < corte:
            raise serializers.ValidationError({"limite_pago": "La fecha límite no puede ser antes del corte."})
        return attrs


class BankSyncSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankSync
        exclude = ["creado", "actualizado"]


class MovementSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source="categoria.nombre", read_only=True, default=None)
    medio_nombre = serializers.CharField(source="medio.nombre", read_only=True, default="Efectivo")

    class Meta:
        model = Movement
        fields = [
            "id", "fecha", "tipo", "monto", "categoria", "categoria_nombre", "medio", "medio_nombre", "destino",
            "meses", "nota", "programado", "recurrente", "ocurrencia", "deuda", "meta",
        ]  # fmt: skip

    def validate(self, attrs):
        tipo = attrs.get("tipo", getattr(self.instance, "tipo", None))
        destino = attrs.get("destino", getattr(self.instance, "destino", None))
        if tipo == Movement.Kind.CARD_PAYMENT:
            if destino is None:
                raise serializers.ValidationError({"destino": "Elige la tarjeta que pagas."})
            if destino.tipo != Card.Kind.CREDIT:
                raise serializers.ValidationError({"destino": "Solo se pagan tarjetas de crédito."})
        if attrs.get("meses", 1) > 1 and tipo != Movement.Kind.EXPENSE:
            raise serializers.ValidationError({"meses": "Solo los gastos van a meses."})
        return attrs


class RecurringSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recurring
        exclude = ["creado", "actualizado"]


class DebtSerializer(serializers.ModelSerializer):
    abonado = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    falta = serializers.SerializerMethodField()

    class Meta:
        model = Debt
        exclude = ["creado", "actualizado"]

    def get_falta(self, obj) -> str:
        abonado = getattr(obj, "abonado", None) or Decimal("0")
        return str(max(Decimal("0"), obj.monto - abonado).quantize(Decimal("0.01")))


class GoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Goal
        exclude = ["creado", "actualizado"]
