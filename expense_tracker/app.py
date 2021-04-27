"""Menus and the flows that read input and change the tracker."""

from datetime import date
from pathlib import Path
from typing import Callable, NoReturn, Optional, Sequence, TypeVar

from expense_tracker import config, console, fields, storage, ui
from expense_tracker.console import GoBack
from expense_tracker.models import Expense, Settings
from expense_tracker.tracker import ExpenseFilter, ExpenseTracker

T = TypeVar("T")
MenuOption = tuple[str, str, Callable[[], None]]


def main() -> int:
    console.use_utf8()
    data_path = config.DATA_FILE
    try:
        data_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        console.print_line(f"Could not create {_shown_path(data_path.parent)}: {error}")
        return 1

    try:
        tracker = storage.load_tracker(data_path)
    except storage.StorageError as error:
        console.print_line(f"{_shown_path(data_path)} cannot be loaded.")
        console.print_line(str(error))
        console.print_line("It was left unchanged. Fix or move it, then start again.")
        return 1

    try:
        ExpenseTrackerApp(tracker, data_path).run()
    except (EOFError, KeyboardInterrupt):
        console.print_line()

    console.print_text("Goodbye.")
    return 0


class ExpenseTrackerApp:
    def __init__(self, tracker: ExpenseTracker, data_path: Path) -> None:
        self._tracker = tracker
        self._data_path = data_path

    def run(self) -> None:
        self._run_menu("Main Menu", (
            ("1", "Dashboard", self._show_dashboard),
            ("2", "Expenses", self._expenses_menu),
            ("3", "Search expenses", self._search_expenses),
            ("4", "Monthly report", self._show_month_report),
            ("5", "Yearly report", self._show_year_report),
            ("6", "Budgets", self._budgets_menu),
            ("7", "Categories", self._categories_menu),
            ("8", "Export to CSV", self._export_csv),
            ("9", "Settings", self._change_settings),
        ), config.KEY_EXIT, "Exit")

    def _run_menu(self, title: str, options: Sequence[MenuOption], leave_key: str, leave_label: str) -> None:
        actions = {key: action for key, _, action in options}
        prompt = f"Option ({options[0][0]}-{options[-1][0]}, {leave_key})"
        while True:
            console.print_header(title)
            console.print_menu([(key, label) for key, label, _ in options] + [(leave_key, leave_label)])
            console.print_footer()
            choice = console.ask_choice(prompt, [*actions, leave_key])
            if choice == leave_key:
                return

            try:
                actions[choice]()
            except GoBack:
                pass

    def _expenses_menu(self) -> None:
        self._run_menu("Expenses", (
            ("1", "List expenses", self._list_expenses),
            ("2", "Add an expense", self._add_expense),
            ("3", "Edit an expense", self._edit_expense),
            ("4", "Delete an expense", self._delete_expense),
        ), config.KEY_BACK, "Back")

    def _budgets_menu(self) -> None:
        self._run_menu("Budgets", (
            ("1", "Budget status this month", self._show_budget_status),
            ("2", "Set a monthly budget", self._set_budget),
            ("3", "Remove a budget", self._remove_budget),
        ), config.KEY_BACK, "Back")

    def _categories_menu(self) -> None:
        self._run_menu("Categories", (
            ("1", "List categories", self._list_categories),
            ("2", "Add a category", self._add_category),
            ("3", "Rename a category", self._rename_category),
            ("4", "Delete a category", self._delete_category),
        ), config.KEY_BACK, "Back")

    def _show_dashboard(self) -> None:
        console.print_header("Dashboard")
        ui.print_dashboard(self._tracker, date.today())
        self._finish()

    def _show_month_report(self) -> None:
        console.print_header("Monthly Report")
        today = date.today()
        year, month = console.ask(
            f"Month ({config.MONTH_FORMAT_LABEL}, blank for this month)",
            lambda text: fields.parse_month(text) if text else (today.year, today.month),
        )

        console.print_line()
        ui.print_month_report(self._tracker, year, month, today)
        self._finish()

    def _show_year_report(self) -> None:
        console.print_header("Yearly Report")
        today = date.today()
        year = console.ask(f"Year ({config.YEAR_FORMAT_LABEL}, blank for this year)", lambda text: fields.parse_year(text) if text else today.year)
        console.print_line()
        ui.print_year_report(self._tracker, year, today)
        self._finish()

    def _list_expenses(self) -> None:
        console.print_header("All Expenses")
        self._require_expenses()
        ui.print_expense_list(self._tracker, self._tracker.expenses(), "listed")
        self._finish()

    def _add_expense(self) -> None:
        console.print_header("Add an Expense")
        console.print_text(f"{config.KEY_BACK} goes back at any prompt.")
        console.print_line()
        today = date.today()
        spent_on = console.ask(
            f"Date ({config.DATE_FORMAT_LABEL}, blank for today)",
            lambda text: _parse_spent_on(text, today) if text else today,
        )

        amount = console.ask(ui.amount_heading(self._tracker, "Amount"), fields.parse_amount)
        category = self._ask_category("Category")
        description = console.ask("Description", fields.parse_description)
        expense = self._tracker.add_expense(spent_on, amount, category, description)
        self._save()
        self._report(f"Expense #{expense.expense_id} added.")

    def _edit_expense(self) -> None:
        console.print_header("Edit an Expense")
        self._require_expenses()
        expense = self._ask_expense()
        console.print_line()
        ui.print_expense_details(self._tracker, expense)
        console.print_line()
        console.print_text(f"{config.KEY_KEEP} keeps the current value, {config.KEY_BACK} goes back.")
        console.print_line()
        today = date.today()
        spent_on = console.ask(f"Date [{fields.format_date(expense.spent_on)}]", lambda text: _parse_spent_on(text, today), expense.spent_on)
        amount = console.ask(
            f"{ui.amount_heading(self._tracker, 'Amount')} [{fields.format_amount(expense.amount)}]", fields.parse_amount, expense.amount
        )

        category = self._ask_category("Category", current=expense.category)
        description = console.ask(f"Description [{expense.description}]", fields.parse_description, expense.description)
        self._tracker.update_expense(Expense(expense.expense_id, spent_on, amount, category, description))
        self._save()
        self._report(f"Expense #{expense.expense_id} updated.")

    def _delete_expense(self) -> None:
        console.print_header("Delete an Expense")
        self._require_expenses()
        expense = self._ask_expense()
        console.print_line()
        ui.print_expense_details(self._tracker, expense)
        console.print_line()
        if not console.confirm("Delete this expense?"):
            self._report("Nothing was deleted.")
            return

        self._tracker.delete_expense(expense.expense_id)
        self._save()
        self._report(f"Expense #{expense.expense_id} deleted.")

    def _search_expenses(self) -> None:
        console.print_header("Search Expenses")
        self._require_expenses()
        console.print_text(f"A blank answer matches anything, and {config.KEY_BACK} goes back.")
        console.print_line()
        keyword = console.read_answer("Keyword in the description")
        category = self._ask_category("Category", allow_blank=True)
        start_date = console.ask(f"From date ({config.DATE_FORMAT_LABEL})", fields.optional(fields.parse_date))
        end_date = console.ask(
            f"To date ({config.DATE_FORMAT_LABEL})",
            fields.optional(_not_below(fields.parse_date, start_date, "The end date cannot be before the start date.")),
        )

        min_amount = console.ask(ui.amount_heading(self._tracker, "Minimum amount"), fields.optional(fields.parse_amount))
        max_amount = console.ask(
            ui.amount_heading(self._tracker, "Maximum amount"),
            fields.optional(_not_below(fields.parse_amount, min_amount, "The maximum amount cannot be below the minimum.")),
        )

        results = self._tracker.find_expenses(ExpenseFilter(keyword, category, start_date, end_date, min_amount, max_amount))
        console.print_line()
        if results:
            ui.print_expense_list(self._tracker, results, "found")
        else:
            console.print_text("No expenses match.")

        self._finish()

    def _export_csv(self) -> None:
        console.print_header("Export to CSV")
        self._require_expenses()
        export_path = config.EXPORT_DIR / config.EXPORT_FILE_NAME.format(date=fields.format_date(date.today()))
        if export_path.exists() and not console.confirm(f"{_shown_path(export_path)} already exists. Replace it?"):
            self._report("Nothing was exported.")
            return

        expenses = self._tracker.expenses()
        try:
            storage.export_csv(reversed(expenses), self._tracker.settings.currency_code, export_path)
        except OSError as error:
            self._report(f"Could not write {_shown_path(export_path)}: {error}")
            return

        self._report(f"Exported {ui.plural(len(expenses), 'expense')} to {_shown_path(export_path)}, oldest first.")

    def _show_budget_status(self) -> None:
        console.print_header("Budget Status")
        today = date.today()
        ui.print_budget_status(self._tracker, today.year, today.month)
        self._finish()

    def _set_budget(self) -> None:
        console.print_header("Set a Monthly Budget")
        category = self._ask_category("Category")
        current = self._tracker.budgets.get(category)
        if current is not None:
            console.print_text(f"{category} has a monthly budget of {ui.money(self._tracker, current)}.")

        limit = console.ask(ui.amount_heading(self._tracker, "Monthly budget"), fields.parse_amount)
        self._tracker.set_budget(category, limit)
        self._save()
        self._report(f"{category} now has a monthly budget of {ui.money(self._tracker, limit)}.")

    def _remove_budget(self) -> None:
        console.print_header("Remove a Budget")
        budgets = self._tracker.budgets
        if not budgets:
            self._stop("No budgets are set yet.")

        def check(category: str) -> None:
            if category not in budgets:
                raise ValueError(f"{category} has no budget.")

        category = self._ask_category("Category", check=check)
        self._tracker.remove_budget(category)
        self._save()
        self._report(f"The budget for {category} was removed.")

    def _list_categories(self) -> None:
        console.print_header("Categories")
        ui.print_category_table(self._tracker)
        self._finish()

    def _add_category(self) -> None:
        console.print_header("Add a Category")
        if len(self._tracker.categories) >= config.MAX_CATEGORIES:
            self._stop(f"No more than {config.MAX_CATEGORIES} categories are allowed.")

        name = console.ask("Name", self._parse_category_name)
        self._tracker.add_category(name)
        self._save()
        self._report(f"Category {name} added.")

    def _rename_category(self) -> None:
        console.print_header("Rename a Category")
        old_name = self._ask_category("Category to rename")
        new_name = console.ask("New name", lambda text: self._parse_category_name(text, renaming=old_name))
        self._tracker.rename_category(old_name, new_name)
        self._save()
        self._report(f"{old_name} renamed to {new_name}.")

    def _delete_category(self) -> None:
        console.print_header("Delete a Category")
        if len(self._tracker.categories) == 1:
            self._stop("At least one category is required.")

        name = self._ask_category("Category to delete")
        replacement = None
        expense_count = self._tracker.category_expense_count(name)
        if expense_count:
            console.print_line()
            console.print_text(f"{name} has {ui.plural(expense_count, 'expense')}. Choose a new category for its expenses.")

            def check(category: str) -> None:
                if category == name:
                    raise ValueError("Choose a different category.")

            replacement = self._ask_category("New category", check=check)

        if name in self._tracker.budgets:
            console.print_text(f"The monthly budget for {name} will be removed as well.")

        console.print_line()
        if not console.confirm(f"Delete {name}?"):
            self._report("Nothing was deleted.")
            return

        self._tracker.delete_category(name, replacement)
        self._save()
        self._report(f"Category {name} deleted." + (f" Its expenses now belong to {replacement}." if replacement else ""))

    def _change_settings(self) -> None:
        console.print_header("Settings")
        ui.print_settings(self._tracker)
        console.print_section("Currencies")
        console.print_line()
        console.print_numbered([f"{code} {symbol}" for code, symbol in config.CURRENCY_PRESETS])
        console.print_line()
        console.print_text("Changing the currency changes only its label; saved amounts are not converted.")
        console.print_line()
        preset = console.ask(f"Currency (1-{len(config.CURRENCY_PRESETS)}, {config.KEY_CUSTOM_CURRENCY} for custom)", _parse_currency_choice)
        if preset is None:
            code = console.ask("Currency code", fields.parse_currency_code)
            symbol = console.ask("Currency symbol", fields.parse_currency_symbol)
        else:
            code, symbol = preset

        self._tracker.settings = Settings(code, symbol)
        self._save()
        self._report(f"Currency set to {code} ({symbol}).")

    def _ask_category(
        self,
        prompt: str,
        current: Optional[str] = None,
        allow_blank: bool = False,
        check: Optional[Callable[[str], None]] = None,
    ) -> Optional[str]:
        """Ask for a category by number or name; `check` may reject a category by raising ValueError."""

        categories = self._tracker.categories
        console.print_line()
        console.print_numbered(categories)
        console.print_line()

        def parse(text: str) -> Optional[str]:
            if allow_blank and not text:
                return None
            if text.isdecimal() and 1 <= int(text) <= len(categories):
                category: Optional[str] = categories[int(text) - 1]
            else:
                category = self._tracker.find_category(text)

            if category is None:
                raise ValueError(f"Choose a category by its number (1-{len(categories)}) or its name.")
            if check is not None:
                check(category)

            return category

        if current is not None:
            prompt = f"{prompt} [{current}]"
        elif allow_blank:
            prompt = f"{prompt} (blank for any)"

        return console.ask(prompt, parse, current)

    def _ask_expense(self) -> Expense:
        def parse(text: str) -> Expense:
            digits = text.lstrip("#")
            expense = self._tracker.get_expense(int(digits)) if digits.isdecimal() else None
            if expense is None:
                raise ValueError("Enter the ID of an existing expense, as shown in the expense list.")

            return expense

        return console.ask("Expense ID", parse)

    def _parse_category_name(self, text: str, renaming: Optional[str] = None) -> str:
        name = fields.parse_category_name(text)
        self._tracker.check_category_name(name, renaming)
        return name

    def _require_expenses(self) -> None:
        if not self._tracker.expense_count:
            self._stop(ui.NO_EXPENSES_MESSAGE)

    def _save(self) -> None:
        try:
            storage.save_tracker(self._tracker, self._data_path)
        except OSError as error:
            console.print_text(f"Could not save {_shown_path(self._data_path)}: {error}")
            console.print_text("The change is kept in memory and will be written by the next successful save.")

    def _report(self, message: str) -> None:
        console.print_line()
        console.print_text(message)
        self._finish()

    def _stop(self, message: str) -> NoReturn:
        """Show `message`, then return to the menu."""

        console.print_text(message)
        self._finish()
        raise GoBack

    @staticmethod
    def _finish() -> None:
        console.print_footer()
        console.pause()


def _shown_path(path: Path) -> str:
    """Return `path` relative to the project folder, with forward slashes on every platform."""

    return path.relative_to(config.PROJECT_DIR).as_posix()


def _parse_spent_on(text: str, today: date) -> date:
    spent_on = fields.parse_date(text)
    if spent_on > today:
        raise ValueError("An expense date cannot be in the future.")

    return spent_on


def _parse_currency_choice(text: str) -> Optional[tuple[str, str]]:
    """Return the chosen preset as (code, symbol), or None for a custom currency."""

    if text.upper() == config.KEY_CUSTOM_CURRENCY:
        return None
    if text.isdecimal() and 1 <= int(text) <= len(config.CURRENCY_PRESETS):
        return config.CURRENCY_PRESETS[int(text) - 1]

    raise ValueError(f"Choose a currency from 1 to {len(config.CURRENCY_PRESETS)}, or {config.KEY_CUSTOM_CURRENCY} for a custom one.")


def _not_below(parse: Callable[[str], T], lower_bound: Optional[T], message: str) -> Callable[[str], T]:
    """Wrap `parse` so that a value below `lower_bound` is rejected with `message`."""

    def parse_bounded(text: str) -> T:
        value = parse(text)
        if lower_bound is not None and value < lower_bound:
            raise ValueError(message)

        return value

    return parse_bounded
