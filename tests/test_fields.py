import unittest
from datetime import date
from decimal import Decimal

from expense_tracker import fields


class DateFieldTest(unittest.TestCase):
    def test_reads_day_month_year(self):
        self.assertEqual(fields.parse_date("25-02-2021"), date(2021, 2, 25))

    def test_rejects_impossible_or_differently_ordered_dates(self):
        for text in ("31-02-2021", "2021-02-25", "25/02/2021", "25-02-21", "5-04-2021", "05-4-2021", "", "01-01-1899"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                fields.parse_date(text)

    def test_writes_day_month_year(self):
        self.assertEqual(fields.format_date(date(2021, 4, 5)), "05-04-2021")
        self.assertEqual(fields.format_long_date(date(2021, 4, 26)), "Monday, 26-04-2021")

    def test_reads_month_and_year(self):
        self.assertEqual(fields.parse_month("04-2021"), (2021, 4))
        self.assertEqual(fields.parse_year("2021"), 2021)
        self.assertEqual(fields.format_month(2021, 4), "April 2021")
        for parse, text in (
            (fields.parse_month, "13-2021"), (fields.parse_month, "2021-04"), (fields.parse_month, "4-2021"),
            (fields.parse_year, "21"), (fields.parse_year, "1899")
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)


class AmountFieldTest(unittest.TestCase):
    def test_keeps_three_decimal_places(self):
        self.assertEqual(str(fields.parse_amount("12")), "12.000")
        self.assertEqual(str(fields.parse_amount("12.5")), "12.500")
        self.assertEqual(str(fields.parse_amount("999999999.999")), "999999999.999")

    def test_rejects_invalid_amounts(self):
        for text in ("0", "0.000", "-5", "12.3456", "1,000", "1e3", ".5", "abc", "", "1000000000"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                fields.parse_amount(text)

    def test_formats_for_screen_and_file(self):
        self.assertEqual(fields.format_amount(Decimal("1234567.5")), "1,234,567.500")
        self.assertEqual(fields.format_amount(Decimal("-12")), "-12.000")
        self.assertEqual(fields.serialize_amount(Decimal("1234.5")), "1234.500")

    def test_places_the_currency_symbol(self):
        self.assertEqual(fields.format_money(Decimal("12.5"), "$"), "$12.500")
        self.assertEqual(fields.format_money(Decimal("12.5"), "€"), "€12.500")
        self.assertEqual(fields.format_money(Decimal("12.5"), "Rs"), "Rs 12.500")


class TextFieldTest(unittest.TestCase):
    def test_description_length(self):
        self.assertEqual(fields.parse_description("Lunch"), "Lunch")
        for text in ("ab", "x" * 41, "Tab\there"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                fields.parse_description(text)

    def test_category_name_needs_a_letter(self):
        self.assertEqual(fields.parse_category_name("Pets 2"), "Pets 2")
        for text in ("12", "a", "x" * 17):
            with self.subTest(text=text), self.assertRaises(ValueError):
                fields.parse_category_name(text)

    def test_currency_code_and_symbol(self):
        self.assertEqual(fields.parse_currency_code("eur"), "EUR")
        self.assertEqual(fields.parse_currency_symbol("৳"), "৳")
        for parse, text in (
            (fields.parse_currency_code, "EURO"), (fields.parse_currency_code, "U$D"), (fields.parse_currency_symbol, "R s"),
            (fields.parse_currency_symbol, ""), (fields.parse_currency_symbol, "ABCD")
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)

    def test_optional_turns_blank_into_none(self):
        parse = fields.optional(fields.parse_amount)
        self.assertIsNone(parse(""))
        self.assertEqual(parse("5"), Decimal("5.000"))


if __name__ == "__main__":
    unittest.main()
