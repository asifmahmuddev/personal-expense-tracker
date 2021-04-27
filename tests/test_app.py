import io
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Optional
from unittest import mock

from expense_tracker import app, config, storage
from expense_tracker.models import Expense, Settings
from expense_tracker.tracker import ExpenseTracker

SAMPLE_FILE = config.DATA_DIR / "expenses-sample.json"
ADD_LUNCH = ("2", "2", "26-04-2021", "18.4", "food", "Lunch with the team", "")


class ParserTest(unittest.TestCase):
    def test_expense_date_cannot_be_in_the_future(self):
        today = date(2021, 4, 25)
        self.assertEqual(app._parse_spent_on("25-04-2021", today), today)
        with self.assertRaises(ValueError):
            app._parse_spent_on("26-04-2021", today)

    def test_currency_choice_is_a_preset_number_or_the_custom_key(self):
        self.assertEqual(app._parse_currency_choice("10"), ("BDT", "৳"))
        self.assertIsNone(app._parse_currency_choice("c"))
        for text in ("0", "11", "USD", ""):
            with self.subTest(text=text), self.assertRaises(ValueError):
                app._parse_currency_choice(text)

    def test_not_below_rejects_values_under_the_bound(self):
        parse = app._not_below(int, 5, "Too small.")
        self.assertEqual(parse("5"), 5)
        with self.assertRaisesRegex(ValueError, "Too small."):
            parse("4")

        self.assertEqual(app._not_below(int, None, "Too small.")("4"), 4)


class FlowTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / config.DATA_FILE.name

    def run_app(self, *answers: str, tracker: Optional[ExpenseTracker] = None) -> str:
        """Run the main menu on `answers` followed by the exit key, and return what it printed."""

        if tracker is None:
            tracker = storage.load_tracker(self.path)

        with mock.patch("builtins.input", side_effect=[*answers, config.KEY_EXIT]), redirect_stdout(io.StringIO()) as output:
            app.ExpenseTrackerApp(tracker, self.path).run()

        return output.getvalue()

    def saved(self) -> ExpenseTracker:
        return storage.load_tracker(self.path)

    def test_added_expense_is_saved(self):
        output = self.run_app(*ADD_LUNCH, "B")
        self.assertIn("Expense #1 added.", output)
        self.assertEqual(self.saved().get_expense(1), Expense(1, date(2021, 4, 26), Decimal("18.400"), "Food", "Lunch with the team"))

    def test_wrong_answers_are_explained_and_asked_again(self):
        output = self.run_app("2", "2", "31-02-2021", "26-04-2021", "12.3456", "12.5", "99", "1", "ab", "Snack", "", "B")
        for message in ("Enter a real date", "Enter an amount", "Choose a category", "Description must be"):
            self.assertIn(message, output)

        self.assertEqual(self.saved().expense_count, 1)

    def test_back_key_abandons_the_change(self):
        self.run_app("2", "2", "26-04-2021", "B", "B")
        self.assertFalse(self.path.exists())

    def test_edit_keeps_the_fields_left_as_they_are(self):
        self.run_app(*ADD_LUNCH, "3", "#1", "K", "20", "K", "K", "", "B")
        self.assertEqual(self.saved().get_expense(1), Expense(1, date(2021, 4, 26), Decimal("20.000"), "Food", "Lunch with the team"))

    def test_delete_happens_only_when_confirmed(self):
        self.run_app(*ADD_LUNCH, "4", "1", "n", "", "4", "1", "b", "B")
        self.assertEqual(self.saved().expense_count, 1)
        self.run_app("2", "4", "1", "y", "", "B")
        self.assertEqual((self.saved().expense_count, self.saved().next_expense_id), (0, 2))

    def test_currency_is_a_preset_or_custom(self):
        self.run_app("9", "10", "")
        self.assertEqual(self.saved().settings, Settings("BDT", "৳"))
        self.run_app("9", "c", "inr", "Rs", "")
        self.assertEqual(self.saved().settings, Settings("INR", "Rs"))

    def test_every_report_shows_the_sample_data(self):
        output = self.run_app(
            "1", "",
            "3", "groceries", "", "01-04-2021", "", "", "", "",
            "4", "04-2021", "",
            "5", "2021", "",
            "6", "1", "", "B",
            "7", "1", "", "B",
            tracker=storage.load_tracker(SAMPLE_FILE),
        )

        for line in (
            "4 expenses found, totaling $259.520.",
            "Largest         $950.000, #35 Rent for April",
            "Busiest month   ",
            "9 categories, 6 with a monthly budget.",
        ):
            self.assertIn(line, output)

        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
