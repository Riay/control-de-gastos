"""Motor financiero puro: sin Django, sin base de datos, sin E/S.

Todas las reglas de dinero viven aquí para poder probarlas de forma aislada y
reutilizarlas desde la API, comandos de importación o tareas programadas.
"""

from .cards import CardStatus, card_status, estimate_minimum, payoff_periods, period_rate
from .cycles import next_cut, next_due
from .deferral import DeferralQuote, quote_deferral
from .money import IVA, D, q
from .recurring import Frequency, Schedule, occurrences
from .summary import Entry, MonthSummary, month_summary
from .types import BankSync, CardTerms, Cycle, MsiPlan, Statement, Txn, TxnKind

__all__ = [
    "IVA",
    "BankSync",
    "CardStatus",
    "CardTerms",
    "Cycle",
    "D",
    "DeferralQuote",
    "Entry",
    "Frequency",
    "MonthSummary",
    "MsiPlan",
    "Schedule",
    "Statement",
    "Txn",
    "TxnKind",
    "card_status",
    "estimate_minimum",
    "month_summary",
    "next_cut",
    "next_due",
    "occurrences",
    "payoff_periods",
    "period_rate",
    "q",
    "quote_deferral",
]
