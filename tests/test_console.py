import io
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from unittest import mock

from expense_tracker import config, console, fields


def answer(answers, function, *arguments):
    """Call `function` with `answers` fed to input() in turn; return its result and what it printed."""

    with mock.patch("builtins.input", side_effect=answers), redirect_stdout(io.StringIO()) as output:
        result = function(*arguments)

    return result, output.getvalue()


class LayoutTest(unittest.TestCase):
    def test_bar_fills_in_proportion_and_caps_at_full(self):
        self.assertEqual(console.format_bar(Decimal(0)), "[....................]   0%")
        self.assertEqual(console.format_bar(Decimal("0.5")), "[##########..........]  50%")
        self.assertEqual(console.format_bar(Decimal("1.07")), "[####################] 107%")

    def test_table_pads_and_aligns_each_column(self):
        columns = (console.Column("Name", 6), console.Column("Total", 7, align_right=True))
        _, output = answer([], console.print_table, columns, [("Food", "12.500")])
        self.assertEqual(output, "  Name      Total\n\n  Food     12.500\n")

    def test_numbered_labels_wrap_to_fit_the_screen(self):
        _, output = answer([], console.print_numbered, ["x" * config.CATEGORY_NAME_MAX_LENGTH] * config.MAX_CATEGORIES)
        lines = output.splitlines()
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(len(line) <= config.SCREEN_WIDTH for line in lines))
        self.assertTrue(lines[0].startswith(console.INDENT + " 1. "))


class InputTest(unittest.TestCase):
    def test_asks_again_until_the_answer_is_valid(self):
        amount, output = answer(["abc", " 12.5 "], console.ask, "Amount", fields.parse_amount)
        self.assertEqual(amount, Decimal("12.500"))
        self.assertIn("Enter an amount", output)

    def test_keep_key_returns_the_current_value(self):
        amount, _ = answer(["k"], console.ask, "Amount", fields.parse_amount, Decimal("3.000"))
        self.assertEqual(amount, Decimal("3.000"))

    def test_back_key_goes_back(self):
        for function, arguments in ((console.ask, ("Amount", fields.parse_amount)), (console.confirm, ("Delete it?",))):
            with self.subTest(function=function.__name__), self.assertRaises(console.GoBack):
                answer(["b"], function, *arguments)

    def test_choice_ignores_case_and_rejects_other_keys(self):
        confirmed, output = answer(["x", "y"], console.confirm, "Delete it?")
        self.assertTrue(confirmed)
        self.assertIn("Choose one of Y, N.", output)


if __name__ == "__main__":
    unittest.main()
