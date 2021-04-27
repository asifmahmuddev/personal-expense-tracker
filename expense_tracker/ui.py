"""Screens that show the tracker's records and summaries."""

import calendar
from datetime import date
from decimal import Decimal
from typing import Optional, Sequence

from expense_tracker import config, console, fields
from expense_tracker.console import Column
from expense_tracker.models import BudgetStatus, Expense, PeriodSummary
from expense_tracker.tracker import ExpenseTracker, previous_month

NO_EXPENSES_MESSAGE = "No expenses recorded yet."

AMOUNT_WIDTH = len(fields.format_amount(config.MAX_AMOUNT))
DATE_WIDTH = len(config.DATE_FORMAT_LABEL)
COUNT_HEADING = "Expenses"


def plural(count: int, noun: str, plural_noun: Optional[str] = None) -> str:
    form = noun if count == 1 else (plural_noun or noun + "s")
    return f"{count} {form}"


def money(tracker: ExpenseTracker, amount: Decimal) -> str:
    return fields.format_money(amount, tracker.settings.currency_symbol)


def amount_heading(tracker: ExpenseTracker, label: str) -> str:
    return f"{label} ({tracker.settings.currency_code})"


def print_expense_table(tracker: ExpenseTracker, expenses: Sequence[Expense]) -> None:
    id_width = max([len("ID"), *(len(str(expense.expense_id)) for expense in expenses)])
    columns = (
        Column("ID", id_width, align_right=True),
        Column("Date", DATE_WIDTH),
        Column("Category", config.CATEGORY_NAME_MAX_LENGTH),
        Column("Description", config.DESCRIPTION_MAX_LENGTH),
        Column(amount_heading(tracker, "Amount"), AMOUNT_WIDTH, align_right=True),
    )
    rows = [
        (str(expense.expense_id), fields.format_date(expense.spent_on), expense.category, expense.description, fields.format_amount(expense.amount))
        for expense in expenses
    ]

    console.print_table(columns, rows)


def print_expense_list(tracker: ExpenseTracker, expenses: Sequence[Expense], verb: str) -> None:
    """Print the expenses with a closing line such as "3 expenses found, totaling $12.000."."""

    print_expense_table(tracker, expenses)
    total = sum((expense.amount for expense in expenses), Decimal(0))
    console.print_line()
    console.print_text(f"{plural(len(expenses), 'expense')} {verb}, totaling {money(tracker, total)}.")


def print_expense_details(tracker: ExpenseTracker, expense: Expense) -> None:
    console.print_field("ID", f"#{expense.expense_id}")
    console.print_field("Date", fields.format_date(expense.spent_on))
    console.print_field("Amount", money(tracker, expense.amount))
    console.print_field("Category", expense.category)
    console.print_field("Description", expense.description)


def print_dashboard(tracker: ExpenseTracker, today: date) -> None:
    this_month = tracker.month_summary(today.year, today.month, today)
    last_month = tracker.month_summary(*previous_month(today.year, today.month), today)
    statuses = tracker.budget_statuses(today.year, today.month)

    console.print_field("Today", fields.format_long_date(today))
    console.print_field("This month", _spent_text(tracker, this_month))
    console.print_field("Last month", _spent_text(tracker, last_month))
    console.print_field("Daily average", _daily_average_text(tracker, this_month))
    console.print_field("Top category", _top_category_text(tracker, this_month))
    if statuses:
        limit = sum((status.limit for status in statuses), Decimal(0))
        spent = sum((status.spent for status in statuses), Decimal(0))
        console.print_field("Budgets", f"{money(tracker, spent)} of {money(tracker, limit)} used, {console.format_percent(spent / limit)}")

    console.print_field("All time", f"{money(tracker, tracker.total_spent())} across {plural(tracker.expense_count, 'expense')}")

    alerts = [status for status in statuses if status.needs_attention]
    if alerts:
        console.print_section("Budget alerts")
        console.print_text(f"These budgets are {console.format_percent(config.BUDGET_WARNING_RATIO)} or more used this month.")
        console.print_line()
        print_budget_table(tracker, alerts)

    console.print_section("Recent expenses")
    recent = tracker.expenses()[:config.RECENT_EXPENSE_COUNT]
    if recent:
        console.print_line()
        print_expense_table(tracker, recent)
    else:
        console.print_text(NO_EXPENSES_MESSAGE)


def print_month_report(tracker: ExpenseTracker, year: int, month: int, today: date) -> None:
    summary = tracker.month_summary(year, month, today)
    earlier_year, earlier_month = previous_month(year, month)
    earlier = tracker.month_summary(earlier_year, earlier_month, today)

    console.print_field("Month", fields.format_month(year, month))
    console.print_field("Spent", _spent_text(tracker, summary))
    console.print_field("Daily average", _daily_average_text(tracker, summary))
    console.print_field("Previous month", f"{money(tracker, earlier.total)} in {fields.format_month(earlier_year, earlier_month)}")
    console.print_field("Change", _change_text(tracker, summary.total - earlier.total))
    if summary.largest is not None:
        largest = summary.largest
        console.print_field("Largest", f"{money(tracker, largest.amount)}, #{largest.expense_id} {largest.description}")

    console.print_section("By category")
    if summary.count:
        console.print_line()
        _print_category_shares(tracker, summary)
    else:
        console.print_text(f"No expenses in {fields.format_month(year, month)}.")


def print_year_report(tracker: ExpenseTracker, year: int, today: date) -> None:
    summary = tracker.year_summary(year, today)
    console.print_field("Year", str(year))
    console.print_field("Spent", _spent_text(tracker, summary))
    console.print_field("Daily average", _daily_average_text(tracker, summary))
    if not summary.count:
        console.print_line()
        console.print_text(f"No expenses in {year}.")
        return

    months = {month: tracker.month_summary(year, month, today) for month in range(1, 13)}
    busiest = max(months, key=lambda month: months[month].total)
    console.print_field("Busiest month", f"{calendar.month_name[busiest]}, {money(tracker, months[busiest].total)}")

    console.print_section("By month")
    console.print_line()
    month_width = max(map(len, calendar.month_name))
    rows = [(calendar.month_name[month], month_summary.count, month_summary.total) for month, month_summary in months.items()]
    _print_shares(tracker, Column("Month", month_width), rows, summary.total)

    console.print_section("By category")
    console.print_line()
    _print_category_shares(tracker, summary)


def _print_category_shares(tracker: ExpenseTracker, summary: PeriodSummary) -> None:
    rows = [(total.category, total.count, total.total) for total in summary.category_totals]
    _print_shares(tracker, Column("Category", config.CATEGORY_NAME_MAX_LENGTH), rows, summary.total)


def _print_shares(tracker: ExpenseTracker, label_column: Column, rows: Sequence[tuple[str, int, Decimal]], grand_total: Decimal) -> None:
    columns = (
        label_column,
        Column(COUNT_HEADING, len(COUNT_HEADING), align_right=True),
        Column(amount_heading(tracker, "Spent"), AMOUNT_WIDTH, align_right=True),
        Column("Share", console.BAR_CELL_WIDTH),
    )
    console.print_table(columns, [
        (label, str(count), fields.format_amount(total), console.format_bar(total / grand_total))
        for label, count, total in rows
    ])


def print_budget_status(tracker: ExpenseTracker, year: int, month: int) -> None:
    statuses = tracker.budget_statuses(year, month)
    console.print_field("Month", fields.format_month(year, month))
    if not statuses:
        console.print_line()
        console.print_text("No budgets are set yet.")
        return

    limit = sum((status.limit for status in statuses), Decimal(0))
    spent = sum((status.spent for status in statuses), Decimal(0))
    over = sum(1 for status in statuses if status.remaining < 0)
    console.print_field("Budgeted", money(tracker, limit))
    console.print_field("Spent", f"{money(tracker, spent)} in budgeted categories")
    console.print_field("Over budget", plural(over, "category", "categories"))
    console.print_line()
    print_budget_table(tracker, statuses)


def print_budget_table(tracker: ExpenseTracker, statuses: Sequence[BudgetStatus]) -> None:
    columns = (
        Column("Category", config.CATEGORY_NAME_MAX_LENGTH),
        Column(amount_heading(tracker, "Budget"), AMOUNT_WIDTH, align_right=True),
        Column(amount_heading(tracker, "Spent"), AMOUNT_WIDTH, align_right=True),
        Column(amount_heading(tracker, "Left"), AMOUNT_WIDTH, align_right=True),
        Column("Used", console.BAR_CELL_WIDTH),
    )
    console.print_table(columns, [
        (
            status.category,
            fields.format_amount(status.limit),
            fields.format_amount(status.spent),
            fields.format_amount(status.remaining),
            console.format_bar(status.used_ratio),
        )
        for status in statuses
    ])


def print_category_table(tracker: ExpenseTracker) -> None:
    totals = {total.category: total for total in tracker.category_totals()}
    budgets = tracker.budgets
    categories = tracker.categories
    columns = (
        Column("No.", max(len("No."), len(str(len(categories)))), align_right=True),
        Column("Category", config.CATEGORY_NAME_MAX_LENGTH),
        Column(COUNT_HEADING, len(COUNT_HEADING), align_right=True),
        Column(amount_heading(tracker, "Spent"), AMOUNT_WIDTH, align_right=True),
        Column(amount_heading(tracker, "Budget"), AMOUNT_WIDTH, align_right=True),
    )

    rows = []
    for number, category in enumerate(categories, start=1):
        total = totals.get(category)
        rows.append((
            str(number),
            category,
            str(total.count if total else 0),
            fields.format_amount(total.total if total else Decimal(0)),
            fields.format_amount(budgets[category]) if category in budgets else "-",
        ))

    console.print_table(columns, rows)
    console.print_line()
    console.print_text(f"{plural(len(categories), 'category', 'categories')}, {len(budgets)} with a monthly budget.")


def print_settings(tracker: ExpenseTracker) -> None:
    console.print_field("Currency", f"{tracker.settings.currency_code} ({tracker.settings.currency_symbol})")


def _spent_text(tracker: ExpenseTracker, summary: PeriodSummary) -> str:
    return f"{money(tracker, summary.total)} across {plural(summary.count, 'expense')}"


def _daily_average_text(tracker: ExpenseTracker, summary: PeriodSummary) -> str:
    if not summary.days_counted:
        return "None yet"

    return f"{money(tracker, summary.daily_average)} over {plural(summary.days_counted, 'day')}"


def _top_category_text(tracker: ExpenseTracker, summary: PeriodSummary) -> str:
    if not summary.category_totals:
        return "None yet"

    top = summary.category_totals[0]
    return f"{top.category}, {money(tracker, top.total)}"


def _change_text(tracker: ExpenseTracker, difference: Decimal) -> str:
    if difference > 0:
        return f"{money(tracker, difference)} more than the previous month"
    if difference < 0:
        return f"{money(tracker, -difference)} less than the previous month"

    return "Same as the previous month"
