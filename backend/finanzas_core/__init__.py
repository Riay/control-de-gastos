"""Motor financiero puro: sin Django, sin base de datos, sin E/S.

Todas las reglas de dinero viven aquí para poder probarlas de forma aislada y
reutilizarlas desde la API, comandos de importación o tareas programadas.
"""

from .agenda import (
    Adjustment,
    CardPayment,
    DeferralInfo,
    Fortnight,
    LinkedPayment,
    Occurrence,
    PaymentPlan,
    PlainMovement,
    RecurringDef,
    card_payments,
    fortnights,
    month_occurrences,
)
from .cards import CardStatus, card_status, estimate_minimum, payoff_periods, period_rate
from .cycles import next_cut, next_due
from .deferral import DeferralQuote, quote_deferral
from .money import IVA, D, q
from .payoff import DebtInput, PaidOff, PayoffResult, Strategy, minimum_total, simulate, suggested_budget
from .recurring import Frequency, Schedule, occurrences
from .summary import Entry, MonthSummary, month_summary
from .types import BankSync, CardTerms, Cycle, MsiPlan, Statement, Txn, TxnKind

__all__ = [
    "IVA",
    "Adjustment",
    "BankSync",
    "CardPayment",
    "CardStatus",
    "CardTerms",
    "Cycle",
    "D",
    "DebtInput",
    "DeferralInfo",
    "DeferralQuote",
    "Entry",
    "Fortnight",
    "Frequency",
    "LinkedPayment",
    "MonthSummary",
    "MsiPlan",
    "Occurrence",
    "PaidOff",
    "PaymentPlan",
    "PayoffResult",
    "PlainMovement",
    "RecurringDef",
    "Schedule",
    "Statement",
    "Strategy",
    "Txn",
    "TxnKind",
    "card_payments",
    "card_status",
    "estimate_minimum",
    "fortnights",
    "minimum_total",
    "month_occurrences",
    "month_summary",
    "next_cut",
    "next_due",
    "occurrences",
    "payoff_periods",
    "period_rate",
    "q",
    "quote_deferral",
    "simulate",
    "suggested_budget",
]
