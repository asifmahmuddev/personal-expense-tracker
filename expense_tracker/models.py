"""Records the tracker stores and the summaries it reports."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional

from expense_tracker import config


@dataclass(frozen=True)
class Expense:
    expense_id: int
    spent_on: date
    amount: Decimal
    category: str
    description: str


@dataclass(frozen=True)
class Settings:
    currency_code: str = config.DEFAULT_CURRENCY_CODE
    currency_symbol: str = config.DEFAULT_CURRENCY_SYMBOL


@dataclass(frozen=True)
class CategoryTotal:
    category: str
    total: Decimal
    count: int


@dataclass(frozen=True)
class PeriodSummary:
    total: Decimal
    count: int
    category_totals: tuple[CategoryTotal, ...]
    largest: Optional[Expense]
    # Days of the period up to and including today; the daily average spreads the total over them.
    days_counted: int

    @property
    def daily_average(self) -> Decimal:
        if not self.days_counted:
            return Decimal(0)

        return (self.total / self.days_counted).quantize(config.AMOUNT_STEP)


@dataclass(frozen=True)
class BudgetStatus:
    category: str
    limit: Decimal
    spent: Decimal

    @property
    def remaining(self) -> Decimal:
        return self.limit - self.spent

    @property
    def used_ratio(self) -> Decimal:
        return self.spent / self.limit

    @property
    def needs_attention(self) -> bool:
        return self.used_ratio >= config.BUDGET_WARNING_RATIO
