import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from expense_tracker import config, storage
from expense_tracker.models import Settings
from expense_tracker.tracker import ExpenseTracker


def make_tracker() -> ExpenseTracker:
    tracker = ExpenseTracker(settings=Settings("EUR", "€"), categories=("Food", "Housing"))
    tracker.set_budget("Food", Decimal("300.000"))
    tracker.add_expense(date(2021, 4, 5), Decimal("12.500"), "Food", "Café au lait")
    tracker.add_expense(date(2021, 4, 1), Decimal("950.000"), "Housing", "Rent, April")
    tracker.add_expense(date(2021, 4, 6), Decimal("1.000"), "Food", "Removed later")
    tracker.delete_expense(3)
    return tracker


class StorageTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.path = self.directory / config.DATA_FILE.name

    def write(self, document) -> None:
        self.path.write_text(json.dumps(document), encoding="utf-8")

    def valid_document(self) -> dict:
        storage.save_tracker(make_tracker(), self.path)
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_missing_file_gives_a_new_tracker(self):
        tracker = storage.load_tracker(self.path)
        self.assertEqual(tracker.categories, config.DEFAULT_CATEGORIES)
        self.assertEqual(tracker.settings, Settings())
        self.assertEqual(tracker.expense_count, 0)

    def test_round_trip_keeps_every_record(self):
        original = make_tracker()
        storage.save_tracker(original, self.path)
        loaded = storage.load_tracker(self.path)
        self.assertEqual(loaded.settings, original.settings)
        self.assertEqual(loaded.categories, original.categories)
        self.assertEqual(loaded.budgets, original.budgets)
        self.assertEqual(loaded.expenses(), original.expenses())
        self.assertEqual(loaded.next_expense_id, 4)

    def test_saved_file_uses_lf_and_the_display_formats(self):
        storage.save_tracker(make_tracker(), self.path)
        content = self.path.read_bytes()
        self.assertNotIn(b"\r", content)
        self.assertTrue(content.endswith(b"}\n"))
        text = content.decode("utf-8")
        self.assertIn('"date": "05-04-2021"', text)
        self.assertIn('"amount": "12.500"', text)
        self.assertIn("Café au lait", text)
        self.assertEqual([path.name for path in self.directory.iterdir()], [config.DATA_FILE.name])

    def test_saving_creates_a_missing_folder(self):
        path = self.directory / "data" / config.DATA_FILE.name
        storage.save_tracker(make_tracker(), path)
        self.assertEqual(storage.load_tracker(path).expense_count, 2)

    def test_unreadable_file_is_reported_and_left_alone(self):
        self.path.write_text("{ not json", encoding="utf-8")
        with self.assertRaises(storage.StorageError):
            storage.load_tracker(self.path)

        self.assertEqual(self.path.read_text(encoding="utf-8"), "{ not json")

    def test_invalid_records_name_the_problem(self):
        cases = (
            (lambda document: document["expenses"][0].update(amount="12.3456"), "Expense 1, field 'amount'"),
            (lambda document: document["expenses"][0].update(date="2021-04-01"), "Expense 1, field 'date'"),
            (lambda document: document["expenses"][1].update(id=True), "Expense 2, field 'id'"),
            (lambda document: document["expenses"][1].pop("category"), "Expense 2 has no 'category' field"),
            (lambda document: document["expenses"][1].update(category="Travel"), "No category is named Travel"),
            (lambda document: document["settings"].update(currency_code="EURO"), "Settings, field 'currency_code'"),
            (lambda document: document.update(next_expense_id=2), "next expense ID"),
            (lambda document: document.update(budgets=[]), "'budgets' field must be an object"),
        )

        for change, expected in cases:
            document = self.valid_document()
            change(document)
            self.write(document)
            with self.subTest(expected=expected):
                with self.assertRaises(storage.StorageError) as caught:
                    storage.load_tracker(self.path)

                self.assertIn(expected, str(caught.exception))

    def test_export_writes_lf_csv_oldest_first(self):
        tracker = make_tracker()
        export_path = self.directory / "exports" / config.EXPORT_FILE_NAME.format(date="26-04-2021")
        storage.export_csv(reversed(tracker.expenses()), tracker.settings.currency_code, export_path)
        self.assertEqual(export_path.read_bytes().decode("utf-8"), (
            "ID,Date,Category,Description,Amount,Currency\n"
            "2,01-04-2021,Housing,\"Rent, April\",950.000,EUR\n"
            "1,05-04-2021,Food,Café au lait,12.500,EUR\n"
        ))


if __name__ == "__main__":
    unittest.main()
