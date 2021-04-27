import unittest
from datetime import date
from decimal import Decimal

from expense_tracker import config
from expense_tracker.models import Expense
from expense_tracker.tracker import ExpenseFilter, ExpenseTracker, days_counted, previous_month


def make_tracker() -> ExpenseTracker:
    tracker = ExpenseTracker(categories=("Food", "Housing", "Transport"))
    tracker.add_expense(date(2021, 3, 28), Decimal("40.000"), "Food", "Weekly groceries")
    tracker.add_expense(date(2021, 4, 1), Decimal("950.000"), "Housing", "Rent for April")
    tracker.add_expense(date(2021, 4, 3), Decimal("62.500"), "Food", "Weekly groceries")
    tracker.add_expense(date(2021, 4, 6), Decimal("45.000"), "Transport", "Monthly bus pass")
    tracker.add_expense(date(2021, 4, 10), Decimal("71.250"), "Food", "Dinner with friends")
    return tracker


class ExpenseTest(unittest.TestCase):
    def test_ids_increase_and_are_never_reused(self):
        tracker = make_tracker()
        tracker.delete_expense(5)
        expense = tracker.add_expense(date(2021, 4, 12), Decimal("9.000"), "Food", "Coffee beans")
        self.assertEqual(expense.expense_id, 6)
        self.assertIsNone(tracker.get_expense(5))

    def test_lists_newest_first(self):
        self.assertEqual([expense.expense_id for expense in make_tracker().expenses()], [5, 4, 3, 2, 1])

    def test_same_day_expenses_list_the_later_one_first(self):
        tracker = make_tracker()
        tracker.add_expense(date(2021, 4, 1), Decimal("3.000"), "Food", "Coffee")
        self.assertEqual([expense.expense_id for expense in tracker.expenses()], [5, 4, 3, 6, 2, 1])

    def test_update_replaces_the_expense(self):
        tracker = make_tracker()
        tracker.update_expense(Expense(3, date(2021, 4, 4), Decimal("60.000"), "Food", "Groceries"))
        self.assertEqual(tracker.get_expense(3), Expense(3, date(2021, 4, 4), Decimal("60.000"), "Food", "Groceries"))

    def test_rejects_unknown_ids_and_categories(self):
        tracker = make_tracker()
        with self.assertRaises(ValueError):
            tracker.delete_expense(99)
        with self.assertRaises(ValueError):
            tracker.update_expense(Expense(99, date(2021, 4, 4), Decimal("1.000"), "Food", "Groceries"))
        with self.assertRaises(ValueError):
            tracker.add_expense(date(2021, 4, 4), Decimal("1.000"), "Travel", "Train ticket")

    def test_total_spent(self):
        self.assertEqual(make_tracker().total_spent(), Decimal("1168.750"))


class SearchTest(unittest.TestCase):
    def setUp(self):
        self.tracker = make_tracker()

    def found(self, **criteria) -> list[int]:
        return [expense.expense_id for expense in self.tracker.find_expenses(ExpenseFilter(**criteria))]

    def test_empty_filter_matches_everything(self):
        self.assertEqual(self.found(), [5, 4, 3, 2, 1])

    def test_each_criterion_narrows_the_results(self):
        self.assertEqual(self.found(keyword="GROCER"), [3, 1])
        self.assertEqual(self.found(category="Food"), [5, 3, 1])
        self.assertEqual(self.found(start_date=date(2021, 4, 3), end_date=date(2021, 4, 6)), [4, 3])
        self.assertEqual(self.found(min_amount=Decimal("45"), max_amount=Decimal("71.25")), [5, 4, 3])
        self.assertEqual(self.found(category="Food", min_amount=Decimal("50")), [5, 3])


class CategoryTest(unittest.TestCase):
    def test_names_are_unique_ignoring_case(self):
        tracker = make_tracker()
        with self.assertRaises(ValueError):
            tracker.add_category("food")

        self.assertEqual(tracker.find_category("HOUSING"), "Housing")

    def test_rename_moves_expenses_and_budget(self):
        tracker = make_tracker()
        tracker.set_budget("Food", Decimal("300.000"))
        tracker.rename_category("Food", "Groceries")
        self.assertEqual(tracker.categories, ("Groceries", "Housing", "Transport"))
        self.assertEqual(tracker.category_expense_count("Groceries"), 3)
        self.assertEqual(tracker.budgets, {"Groceries": Decimal("300.000")})

    def test_rename_may_change_only_the_case(self):
        tracker = make_tracker()
        tracker.rename_category("Food", "FOOD")
        self.assertIn("FOOD", tracker.categories)

    def test_delete_moves_expenses_to_the_replacement(self):
        tracker = make_tracker()
        tracker.set_budget("Transport", Decimal("80.000"))
        with self.assertRaises(ValueError):
            tracker.delete_category("Transport")

        tracker.delete_category("Transport", replacement="Housing")
        self.assertNotIn("Transport", tracker.categories)
        self.assertEqual(tracker.get_expense(4).category, "Housing")
        self.assertEqual(tracker.budgets, {})

    def test_unused_category_needs_no_replacement(self):
        tracker = make_tracker()
        tracker.add_category("Pets")
        tracker.delete_category("Pets")
        self.assertNotIn("Pets", tracker.categories)

    def test_keeps_at_least_one_and_at_most_the_limit(self):
        tracker = ExpenseTracker(categories=("Food",))
        with self.assertRaises(ValueError):
            tracker.delete_category("Food")

        for number in range(config.MAX_CATEGORIES - 1):
            tracker.add_category(f"Category {number}")

        with self.assertRaises(ValueError):
            tracker.add_category("One too many")

    def test_all_time_totals_are_largest_first(self):
        totals = make_tracker().category_totals()
        self.assertEqual([(total.category, total.total, total.count) for total in totals], [
            ("Housing", Decimal("950.000"), 1),
            ("Food", Decimal("173.750"), 3),
            ("Transport", Decimal("45.000"), 1),
        ])


class BudgetTest(unittest.TestCase):
    def test_status_counts_only_that_month(self):
        tracker = make_tracker()
        tracker.set_budget("Food", Decimal("160.000"))
        tracker.set_budget("Transport", Decimal("80.000"))
        statuses = {status.category: status for status in tracker.budget_statuses(2021, 4)}
        self.assertEqual(statuses["Food"].spent, Decimal("133.750"))
        self.assertTrue(statuses["Food"].needs_attention)
        self.assertFalse(statuses["Transport"].needs_attention)

    def test_over_budget_leaves_a_negative_remainder(self):
        tracker = make_tracker()
        tracker.set_budget("Food", Decimal("100.000"))
        status = tracker.budget_statuses(2021, 4)[0]
        self.assertEqual(status.remaining, Decimal("-33.750"))
        self.assertGreater(status.used_ratio, 1)

    def test_rejects_unknown_categories_and_missing_budgets(self):
        tracker = make_tracker()
        with self.assertRaises(ValueError):
            tracker.set_budget("Travel", Decimal("10.000"))
        with self.assertRaises(ValueError):
            tracker.remove_budget("Food")


class SummaryTest(unittest.TestCase):
    def test_month_summary(self):
        summary = make_tracker().month_summary(2021, 4, today=date(2021, 4, 10))
        self.assertEqual(summary.total, Decimal("1128.750"))
        self.assertEqual(summary.count, 4)
        self.assertEqual([total.category for total in summary.category_totals], ["Housing", "Food", "Transport"])
        self.assertEqual(summary.largest.expense_id, 2)
        self.assertEqual(summary.days_counted, 10)
        self.assertEqual(summary.daily_average, Decimal("112.875"))

    def test_largest_of_equal_amounts_is_the_newest(self):
        tracker = make_tracker()
        tracker.add_expense(date(2021, 4, 2), Decimal("950.000"), "Housing", "Rent deposit")
        self.assertEqual(tracker.month_summary(2021, 4, today=date(2021, 4, 10)).largest.expense_id, 6)

    def test_days_counted_depend_on_today(self):
        start, end = date(2021, 3, 1), date(2021, 3, 31)
        self.assertEqual(days_counted(start, end, date(2021, 4, 10)), 31)
        self.assertEqual(days_counted(start, end, date(2021, 3, 1)), 1)
        self.assertEqual(days_counted(start, end, date(2021, 2, 28)), 0)

    def test_empty_period(self):
        summary = make_tracker().month_summary(2021, 2, today=date(2021, 4, 10))
        self.assertEqual((summary.total, summary.count, summary.largest, summary.daily_average), (Decimal(0), 0, None, Decimal(0)))

    def test_year_summary(self):
        summary = make_tracker().year_summary(2021, today=date(2021, 4, 26))
        self.assertEqual(summary.total, Decimal("1168.750"))
        self.assertEqual(summary.days_counted, 116)

    def test_previous_month_wraps_around_the_year(self):
        self.assertEqual(previous_month(2021, 1), (2020, 12))
        self.assertEqual(previous_month(2021, 4), (2021, 3))


class ConstructionTest(unittest.TestCase):
    def test_rejects_contradictory_records(self):
        expense = Expense(1, date(2021, 4, 1), Decimal("1.000"), "Food", "Coffee")
        for arguments in (
            {"categories": ()},
            {"categories": ("Food", "FOOD")},
            {"categories": ("Food",), "budgets": {"Travel": Decimal("1.000")}},
            {"categories": ("Food",), "expenses": (expense, expense), "next_expense_id": 2},
            {"categories": ("Food",), "expenses": (expense,), "next_expense_id": 1},
        ):
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                ExpenseTracker(**arguments)


if __name__ == "__main__":
    unittest.main()
