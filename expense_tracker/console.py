"""Screen layout and validated line input. Knows nothing about expenses."""

import sys
from decimal import Decimal
from typing import Callable, NamedTuple, Optional, Sequence, TypeVar

from expense_tracker import config

T = TypeVar("T")

INDENT = " " * config.TEXT_INDENT
RULE = "-" * config.SCREEN_WIDTH


class GoBack(Exception):
    """Abandons the current action and returns to the menu that started it; raised by the back key at any prompt."""


class Column(NamedTuple):
    heading: str
    width: int
    align_right: bool = False


def use_utf8() -> None:
    """Read and write UTF-8, so currency symbols survive redirected input and output on any platform."""

    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")


def print_line(text: str = "") -> None:
    print(text.rstrip())


def print_header(title: str) -> None:
    print_line()
    print_line(RULE)
    print_line(config.APP_TITLE.center(config.SCREEN_WIDTH))
    print_line(RULE)
    print_line(title.center(config.SCREEN_WIDTH))
    print_line(("-" * len(title)).center(config.SCREEN_WIDTH))
    print_line()


def print_footer() -> None:
    print_line(RULE)


def print_section(title: str) -> None:
    print_line()
    print_line(INDENT + title)
    print_line(INDENT + "-" * len(title))


def print_text(text: str) -> None:
    print_line(INDENT + text)


def print_field(label: str, value: str) -> None:
    print_line(f"{INDENT}{label:<{config.LABEL_WIDTH}}{value}")


def print_menu(options: Sequence[tuple[str, str]]) -> None:
    for key, label in options:
        print_text(f"{key}. {label}")


def print_numbered(labels: Sequence[str]) -> None:
    """Print labels numbered from 1, in as many columns as fit the screen."""

    number_width = len(str(len(labels)))
    entries = [f"{number:>{number_width}}. {label}" for number, label in enumerate(labels, start=1)]
    entry_width = max(map(len, entries)) + config.COLUMN_GAP
    per_row = max(1, (config.SCREEN_WIDTH - config.TEXT_INDENT) // entry_width)
    for start in range(0, len(entries), per_row):
        print_text("".join(entry.ljust(entry_width) for entry in entries[start:start + per_row]))


def print_table(columns: Sequence[Column], rows: Sequence[Sequence[str]]) -> None:
    print_line(_format_row(columns, [column.heading for column in columns]))
    print_line()
    for row in rows:
        print_line(_format_row(columns, row))


def _format_row(columns: Sequence[Column], cells: Sequence[str]) -> str:
    aligned = (cell.rjust(column.width) if column.align_right else cell.ljust(column.width) for column, cell in zip(columns, cells))
    return " " * config.TABLE_INDENT + (" " * config.COLUMN_GAP).join(aligned)


def format_percent(ratio: Decimal) -> str:
    return f"{round(ratio * 100)}%"


def format_bar(ratio: Decimal) -> str:
    """Return a progress bar filled to `ratio`, capped at full, followed by the percentage."""

    filled = min(config.BAR_WIDTH, round(ratio * config.BAR_WIDTH))
    bar = config.BAR_FILLED_CHAR * filled + config.BAR_EMPTY_CHAR * (config.BAR_WIDTH - filled)
    return f"[{bar}] {format_percent(ratio):>4}"


BAR_CELL_WIDTH = len(format_bar(Decimal(1)))


def read_answer(prompt: str) -> str:
    """Return the stripped answer to `prompt`; the back key raises GoBack."""

    answer = input(f"{INDENT}{prompt}: ").strip()
    if answer.upper() == config.KEY_BACK:
        raise GoBack

    return answer


def ask(prompt: str, parse: Callable[[str], T], current: Optional[T] = None) -> T:
    """
        Ask until `parse` accepts the answer, showing the message of each ValueError it raises.
        When `current` is given, the keep key returns it unchanged.
    """

    while True:
        answer = read_answer(prompt)
        if current is not None and answer.upper() == config.KEY_KEEP:
            return current

        try:
            return parse(answer)
        except ValueError as error:
            print_text(str(error))


def ask_choice(prompt: str, keys: Sequence[str]) -> str:
    """Ask until the answer is one of `keys`, ignoring case, and return that key."""

    while True:
        answer = input(f"{INDENT}{prompt}: ").strip().upper()
        if answer in keys:
            return answer

        print_text(f"Choose one of {', '.join(keys)}.")


def confirm(question: str) -> bool:
    return ask(f"{question} ({config.KEY_YES}/{config.KEY_NO})", _parse_yes_no)


def _parse_yes_no(text: str) -> bool:
    answer = text.upper()
    if answer not in (config.KEY_YES, config.KEY_NO):
        raise ValueError(f"Choose one of {config.KEY_YES}, {config.KEY_NO}.")

    return answer == config.KEY_YES


def pause() -> None:
    input(f"{INDENT}Press Enter to continue.")
