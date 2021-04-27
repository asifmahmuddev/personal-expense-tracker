"""
    Parsing, validation, and formatting of field values.
    Every parser takes text, returns the cleaned value, and raises ValueError with a message meant for the user.
"""

import calendar
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Callable, Optional, TypeVar

from expense_tracker import config

T = TypeVar("T")

_AMOUNT_PATTERN = re.compile(rf"\d{{1,{config.AMOUNT_INTEGER_DIGITS}}}(\.\d{{1,{config.AMOUNT_DECIMAL_PLACES}}})?")
_YEAR_PATTERN = re.compile(r"\d{4}")
_CURRENCY_CODE_PATTERN = re.compile(rf"[A-Z]{{{config.CURRENCY_CODE_LENGTH}}}")


def optional(parse: Callable[[str], T]) -> Callable[[str], Optional[T]]:
    """Wrap `parse` so that blank text yields None."""

    return lambda text: parse(text) if text else None


def parse_date(text: str) -> date:
    return _read_exactly(text, config.DATE_FORMAT, f"Enter a real date as {config.DATE_FORMAT_LABEL}, for example 25-02-2021.").date()


def format_date(value: date) -> str:
    return value.strftime(config.DATE_FORMAT)


def format_long_date(value: date) -> str:
    return value.strftime(config.LONG_DATE_FORMAT)


def parse_month(text: str) -> tuple[int, int]:
    """Return the (year, month) of text written as MM-YYYY."""

    value = _read_exactly(text, config.MONTH_FORMAT, f"Enter a month as {config.MONTH_FORMAT_LABEL}, for example 02-2021.")
    return value.year, value.month


def format_month(year: int, month: int) -> str:
    return f"{calendar.month_name[month]} {year}"


def parse_year(text: str) -> int:
    if not _YEAR_PATTERN.fullmatch(text):
        raise ValueError(f"Enter a year as {config.YEAR_FORMAT_LABEL}, for example 2021.")

    year = int(text)
    _check_year(year)
    return year


def _read_exactly(text: str, date_format: str, message: str) -> datetime:
    """Read `text` written exactly in `date_format`; raise ValueError with `message` otherwise."""

    try:
        value = datetime.strptime(text, date_format)
    except ValueError:
        raise ValueError(message) from None

    _check_year(value.year)
    # strptime also accepts one-digit days and months; writing the value back rejects them.
    if value.strftime(date_format) != text:
        raise ValueError(message)

    return value


def _check_year(year: int) -> None:
    if year < config.MIN_YEAR:
        raise ValueError(f"Enter a year from {config.MIN_YEAR} on.")


def parse_amount(text: str) -> Decimal:
    if not _AMOUNT_PATTERN.fullmatch(text):
        raise ValueError(
            f"Enter an amount such as 12.5 or 1250.750: digits only, up to {config.AMOUNT_DECIMAL_PLACES} decimal places, "
            f"at most {format_amount(config.MAX_AMOUNT)}."
        )

    amount = Decimal(text)
    if amount < config.AMOUNT_STEP:
        raise ValueError("Enter an amount greater than zero.")

    return amount.quantize(config.AMOUNT_STEP)


def format_amount(amount: Decimal) -> str:
    """Format an amount for display, with thousands separators."""

    return f"{amount:,.{config.AMOUNT_DECIMAL_PLACES}f}"


def serialize_amount(amount: Decimal) -> str:
    """Format an amount for a file, without thousands separators."""

    return f"{amount:.{config.AMOUNT_DECIMAL_PLACES}f}"


def format_money(amount: Decimal, symbol: str) -> str:
    """Format an amount with its currency symbol; a symbol ending in a letter, such as Rs, gets a space after it."""

    separator = " " if symbol[-1].isalpha() else ""
    return f"{symbol}{separator}{format_amount(amount)}"


def parse_description(text: str) -> str:
    return _parse_text("Description", text, config.DESCRIPTION_MIN_LENGTH, config.DESCRIPTION_MAX_LENGTH)


def parse_category_name(text: str) -> str:
    name = _parse_text("A category name", text, config.CATEGORY_NAME_MIN_LENGTH, config.CATEGORY_NAME_MAX_LENGTH)
    if not any(character.isalpha() for character in name):
        raise ValueError("A category name needs at least one letter.")

    return name


def parse_currency_code(text: str) -> str:
    code = text.upper()
    if not _CURRENCY_CODE_PATTERN.fullmatch(code):
        raise ValueError(f"A currency code is {config.CURRENCY_CODE_LENGTH} letters, for example USD.")

    return code


def parse_currency_symbol(text: str) -> str:
    symbol = _parse_text("A currency symbol", text, 1, config.CURRENCY_SYMBOL_MAX_LENGTH)
    if any(character.isspace() for character in symbol):
        raise ValueError("A currency symbol cannot contain spaces.")

    return symbol


def _parse_text(label: str, text: str, min_length: int, max_length: int) -> str:
    if not min_length <= len(text) <= max_length:
        raise ValueError(f"{label} must be {min_length} to {max_length} characters long.")
    if not text.isprintable():
        raise ValueError(f"{label} must contain printable characters only.")

    return text
