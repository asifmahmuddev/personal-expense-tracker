"""Expenses, categories, and monthly budgets, with the summaries built from them. Performs no input or output."""

import calendar
import dataclasses
from datetime import date
from decimal import Decimal
from typing import Iterable, Mapping, Optional

from expense_tracker import config
from expense_tracker.models import BudgetStatus, CategoryTotal, Expense, PeriodSummary, Settings


@dataclasses.dataclass(frozen=True)
class ExpenseFilter:
    """Criteria an expense must meet; a criterion left empty matches every expense."""

    keyword: str = ""
    category: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    min_amount: Optional[Decimal] = None
    max_amount: Optional[Decimal] = None

    def matches(self, expense: Expense) -> bool:
        return (
            self.keyword.casefold() in expense.description.casefold()
            and (self.category is None or expense.category == self.category)
            and (self.start_date is None or expense.spent_on >= self.start_date)
            and (self.end_date is None or expense.spent_on <= self.end_date)
            and (self.min_amount is None or expense.amount >= self.min_amount)
            and (self.max_amount is None or expense.amount <= self.max_amount)
        )


def month_bounds(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def previous_month(year: int, month: int) -> tuple[int, int]:
    return (year, month - 1) if month > 1 else (year - 1, 12)


def days_counted(start: date, end: date, today: date) -> int:
    """Return how many days from `start` to `end` have begun by `today`."""

    if today < start:
        return 0

    return (min(end, today) - start).days + 1


class ExpenseTracker:
    def __init__(
        self,
        settings: Settings = Settings(),
        categories: Iterable[str] = config.DEFAULT_CATEGORIES,
        budgets: Optional[Mapping[str, Decimal]] = None,
        expenses: Iterable[Expense] = (),
        next_expense_id: int = 1,
    ) -> None:
        """Build a tracker from saved records; raises ValueError when they contradict each other."""

        self.settings = settings
        self._categories: list[str] = []
        for name in categories:
            self.add_category(name)

        if not self._categories:
            raise ValueError("At least one category is required.")

        self._budgets: dict[str, Decimal] = {}
        for category, limit in (budgets or {}).items():
            self.set_budget(category, limit)

        self._expenses: dict[int, Expense] = {}
        for expense in expenses:
            if expense.expense_id in self._expenses:
                raise ValueError(f"Expense ID {expense.expense_id} is used more than once.")

            self._store(expense)

        if next_expense_id <= max(self._expenses, default=0):
            raise ValueError("The next expense ID must be greater than every expense ID in use.")

        self._next_expense_id = next_expense_id

    @property
    def next_expense_id(self) -> int:
        return self._next_expense_id

    @property
    def expense_count(self) -> int:
        return len(self._expenses)

    def expenses(self) -> list[Expense]:
        """Return every expense, newest first."""

        return _newest_first(self._expenses.values())

    def get_expense(self, expense_id: int) -> Optional[Expense]:
        return self._expenses.get(expense_id)

    def add_expense(self, spent_on: date, amount: Decimal, category: str, description: str) -> Expense:
        expense = Expense(self._next_expense_id, spent_on, amount, category, description)
        self._store(expense)
        self._next_expense_id += 1
        return expense

    def update_expense(self, expense: Expense) -> None:
        """Replace the stored expense that has the same ID."""

        self._require_expense(expense.expense_id)
        self._store(expense)

    def delete_expense(self, expense_id: int) -> None:
        self._require_expense(expense_id)
        del self._expenses[expense_id]

    def find_expenses(self, criteria: ExpenseFilter) -> list[Expense]:
        """Return the expenses that match `criteria`, newest first."""

        return _newest_first(expense for expense in self._expenses.values() if criteria.matches(expense))

    def total_spent(self) -> Decimal:
        return sum((expense.amount for expense in self._expenses.values()), Decimal(0))

    def _store(self, expense: Expense) -> None:
        self._require_category(expense.category)
        self._expenses[expense.expense_id] = expense

    def _require_expense(self, expense_id: int) -> None:
        if expense_id not in self._expenses:
            raise ValueError(f"No expense has ID {expense_id}.")

    @property
    def categories(self) -> tuple[str, ...]:
        return tuple(self._categories)

    def find_category(self, name: str) -> Optional[str]:
        """Return the category named `name`, ignoring case."""

        folded_name = name.casefold()
        return next((category for category in self._categories if category.casefold() == folded_name), None)

    def check_category_name(self, name: str, renaming: Optional[str] = None) -> None:
        """Raise ValueError unless `name` can be added as a category, or can replace the name `renaming`."""

        existing = self.find_category(name)
        if existing is not None and existing != renaming:
            raise ValueError(f"A category named {existing} already exists.")
        if renaming is None and len(self._categories) >= config.MAX_CATEGORIES:
            raise ValueError(f"No more than {config.MAX_CATEGORIES} categories are allowed.")

    def add_category(self, name: str) -> None:
        self.check_category_name(name)
        self._categories.append(name)

    def rename_category(self, old_name: str, new_name: str) -> None:
        self._require_category(old_name)
        self.check_category_name(new_name, renaming=old_name)
        self._categories[self._categories.index(old_name)] = new_name
        self._move_expenses(old_name, new_name)
        if old_name in self._budgets:
            self._budgets[new_name] = self._budgets.pop(old_name)

    def delete_category(self, name: str, replacement: Optional[str] = None) -> None:
        """Delete a category and its budget, moving its expenses to `replacement`, which is required when it has any."""

        self._require_category(name)
        if len(self._categories) == 1:
            raise ValueError("At least one category is required.")
        if self.category_expense_count(name):
            if replacement is None:
                raise ValueError(f"{name} has expenses; choose a category to move them to.")
            if replacement == name:
                raise ValueError("Choose a different category for its expenses.")

            self._require_category(replacement)
            self._move_expenses(name, replacement)

        self._budgets.pop(name, None)
        self._categories.remove(name)

    def category_expense_count(self, name: str) -> int:
        return sum(1 for expense in self._expenses.values() if expense.category == name)

    def category_totals(self) -> tuple[CategoryTotal, ...]:
        """Return the all-time total of each category that has expenses, largest first."""

        return _category_totals(self._expenses.values())

    def _move_expenses(self, from_category: str, to_category: str) -> None:
        for expense in list(self._expenses.values()):
            if expense.category == from_category:
                self._expenses[expense.expense_id] = dataclasses.replace(expense, category=to_category)

    def _require_category(self, name: str) -> None:
        if name not in self._categories:
            raise ValueError(f"No category is named {name}.")

    @property
    def budgets(self) -> dict[str, Decimal]:
        """Return each monthly budget, in category order."""

        return {category: self._budgets[category] for category in self._categories if category in self._budgets}

    def set_budget(self, category: str, limit: Decimal) -> None:
        self._require_category(category)
        self._budgets[category] = limit

    def remove_budget(self, category: str) -> None:
        if category not in self._budgets:
            raise ValueError(f"{category} has no budget.")

        del self._budgets[category]

    def budget_statuses(self, year: int, month: int) -> list[BudgetStatus]:
        spent = {total.category: total.total for total in _category_totals(self._expenses_between(*month_bounds(year, month)))}
        return [BudgetStatus(category, limit, spent.get(category, Decimal(0))) for category, limit in self.budgets.items()]

    def month_summary(self, year: int, month: int, today: date) -> PeriodSummary:
        return self._summarize(*month_bounds(year, month), today)

    def year_summary(self, year: int, today: date) -> PeriodSummary:
        return self._summarize(date(year, 1, 1), date(year, 12, 31), today)

    def _summarize(self, start: date, end: date, today: date) -> PeriodSummary:
        expenses = self._expenses_between(start, end)
        return PeriodSummary(
            total=sum((expense.amount for expense in expenses), Decimal(0)),
            count=len(expenses),
            category_totals=_category_totals(expenses),
            # When several expenses share the largest amount, the newest one is chosen.
            largest=max(expenses, key=lambda expense: (expense.amount, expense.spent_on, expense.expense_id), default=None),
            days_counted=days_counted(start, end, today),
        )

    def _expenses_between(self, start: date, end: date) -> list[Expense]:
        return [expense for expense in self._expenses.values() if start <= expense.spent_on <= end]


def _newest_first(expenses: Iterable[Expense]) -> list[Expense]:
    return sorted(expenses, key=lambda expense: (expense.spent_on, expense.expense_id), reverse=True)


def _category_totals(expenses: Iterable[Expense]) -> tuple[CategoryTotal, ...]:
    amounts: dict[str, Decimal] = {}
    counts: dict[str, int] = {}
    for expense in expenses:
        amounts[expense.category] = amounts.get(expense.category, Decimal(0)) + expense.amount
        counts[expense.category] = counts.get(expense.category, 0) + 1

    totals = (CategoryTotal(category, amounts[category], counts[category]) for category in amounts)
    return tuple(sorted(totals, key=lambda total: (-total.total, total.category)))
