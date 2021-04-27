"""Saving the tracker to a JSON file, loading it back, and exporting expenses to CSV."""

import csv
import json
import os
from pathlib import Path
from typing import Any, Callable, Iterable, TypeVar

from expense_tracker import config, fields
from expense_tracker.models import Expense, Settings
from expense_tracker.tracker import ExpenseTracker

T = TypeVar("T")


class StorageError(Exception):
    """Raised when the data file cannot be read or holds an invalid record; the message refers to the file as "It"."""


def load_tracker(path: Path) -> ExpenseTracker:
    """Return the tracker saved at `path`, or a new one with default settings when the file does not exist."""

    if not path.exists():
        return ExpenseTracker()

    try:
        with path.open(encoding=config.FILE_ENCODING) as file:
            document = json.load(file)
    except (OSError, ValueError) as error:
        raise StorageError(f"It could not be read: {error}") from None

    try:
        return _tracker_from_document(document)
    except ValueError as error:
        raise StorageError(f"It holds an invalid record. {error}") from None


def save_tracker(tracker: ExpenseTracker, path: Path) -> None:
    """
        Write the tracker to `path`, creating its folder when missing.
        The data goes through a temporary file, so an interrupted save leaves the previous file intact.
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(path.name + config.TEMPORARY_FILE_SUFFIX)
    with temporary_path.open("w", encoding=config.FILE_ENCODING, newline="\n") as file:
        json.dump(_document_from_tracker(tracker), file, ensure_ascii=False, indent=config.JSON_INDENT)
        file.write("\n")

    os.replace(temporary_path, path)


def export_csv(expenses: Iterable[Expense], currency_code: str, path: Path) -> None:
    """Write the expenses to `path` as CSV, creating its folder when missing."""

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding=config.FILE_ENCODING, newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(config.EXPORT_COLUMNS)
        for expense in expenses:
            writer.writerow((
                expense.expense_id,
                fields.format_date(expense.spent_on),
                expense.category,
                expense.description,
                fields.serialize_amount(expense.amount),
                currency_code,
            ))


def _document_from_tracker(tracker: ExpenseTracker) -> dict[str, Any]:
    return {
        "settings": {
            "currency_code": tracker.settings.currency_code,
            "currency_symbol": tracker.settings.currency_symbol,
        },
        "categories": list(tracker.categories),
        "budgets": {category: fields.serialize_amount(limit) for category, limit in tracker.budgets.items()},
        "next_expense_id": tracker.next_expense_id,
        "expenses": [
            {
                "id": expense.expense_id,
                "date": fields.format_date(expense.spent_on),
                "category": expense.category,
                "description": expense.description,
                "amount": fields.serialize_amount(expense.amount),
            }
            for expense in reversed(tracker.expenses())
        ],
    }


def _tracker_from_document(document: Any) -> ExpenseTracker:
    settings_record = _field(document, "settings", "The file")
    settings = Settings(
        currency_code=_text_field(settings_record, "currency_code", fields.parse_currency_code, "Settings"),
        currency_symbol=_text_field(settings_record, "currency_symbol", fields.parse_currency_symbol, "Settings"),
    )
    categories = [
        _text_value(name, fields.parse_category_name, f"Category {position}")
        for position, name in enumerate(_list_field(document, "categories", "The file"), start=1)
    ]

    budgets_record = _field(document, "budgets", "The file")
    if not isinstance(budgets_record, dict):
        raise ValueError("The 'budgets' field must be an object.")

    budgets = {category: _text_value(limit, fields.parse_amount, f"Budget for {category}") for category, limit in budgets_record.items()}
    expenses = [_expense_from_record(record, position) for position, record in enumerate(_list_field(document, "expenses", "The file"), start=1)]
    next_expense_id = _id_value(_field(document, "next_expense_id", "The file"), "The 'next_expense_id' field")
    return ExpenseTracker(settings, categories, budgets, expenses, next_expense_id)


def _expense_from_record(record: Any, position: int) -> Expense:
    context = f"Expense {position}"
    return Expense(
        expense_id=_id_value(_field(record, "id", context), f"{context}, field 'id'"),
        spent_on=_text_field(record, "date", fields.parse_date, context),
        amount=_text_field(record, "amount", fields.parse_amount, context),
        category=_text_field(record, "category", str, context),
        description=_text_field(record, "description", fields.parse_description, context),
    )


def _field(record: Any, name: str, context: str) -> Any:
    if not isinstance(record, dict):
        raise ValueError(f"{context} must be an object.")
    if name not in record:
        raise ValueError(f"{context} has no '{name}' field.")

    return record[name]


def _list_field(record: Any, name: str, context: str) -> list[Any]:
    value = _field(record, name, context)
    if not isinstance(value, list):
        raise ValueError(f"The '{name}' field must be a list.")

    return value


def _text_field(record: Any, name: str, parse: Callable[[str], T], context: str) -> T:
    return _text_value(_field(record, name, context), parse, f"{context}, field '{name}'")


def _text_value(value: Any, parse: Callable[[str], T], context: str) -> T:
    if not isinstance(value, str):
        raise ValueError(f"{context} must be text.")

    try:
        return parse(value)
    except ValueError as error:
        raise ValueError(f"{context}: {error}") from None


def _id_value(value: Any, context: str) -> int:
    # bool is a subclass of int, so the exact type is checked.
    if type(value) is not int or value < 1:
        raise ValueError(f"{context} must be a whole number above zero.")

    return value
