"""Every constant in one place: files, formats, field limits, defaults, layout, and keys."""

from decimal import Decimal
from pathlib import Path

APP_TITLE = "Personal Expense Tracker"

# ----- Files -----
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
DATA_FILE = DATA_DIR / "expenses.json"
EXPORT_DIR = DATA_DIR / "exports"
EXPORT_FILE_NAME = "expenses-{date}.csv"
TEMPORARY_FILE_SUFFIX = ".tmp"
FILE_ENCODING = "utf-8"
JSON_INDENT = 4
EXPORT_COLUMNS = ("ID", "Date", "Category", "Description", "Amount", "Currency")

# ----- Dates -----
DATE_FORMAT = "%d-%m-%Y"
DATE_FORMAT_LABEL = "DD-MM-YYYY"
MONTH_FORMAT = "%m-%Y"
MONTH_FORMAT_LABEL = "MM-YYYY"
YEAR_FORMAT_LABEL = "YYYY"
LONG_DATE_FORMAT = "%A, %d-%m-%Y"
MIN_YEAR = 1900

# ----- Amounts -----
AMOUNT_DECIMAL_PLACES = 3
AMOUNT_INTEGER_DIGITS = 9
AMOUNT_STEP = Decimal(1).scaleb(-AMOUNT_DECIMAL_PLACES)
MAX_AMOUNT = Decimal(10) ** AMOUNT_INTEGER_DIGITS - AMOUNT_STEP

# ----- Field limits -----
DESCRIPTION_MIN_LENGTH = 3
DESCRIPTION_MAX_LENGTH = 40
CATEGORY_NAME_MIN_LENGTH = 2
CATEGORY_NAME_MAX_LENGTH = 16
MAX_CATEGORIES = 30
CURRENCY_CODE_LENGTH = 3
CURRENCY_SYMBOL_MAX_LENGTH = 3

# ----- Defaults -----
DEFAULT_CATEGORIES = ("Food", "Transport", "Housing", "Utilities", "Health", "Entertainment", "Shopping", "Education", "Other")
DEFAULT_CURRENCY_CODE = "USD"
DEFAULT_CURRENCY_SYMBOL = "$"
CURRENCY_PRESETS = (
    ("USD", "$"),
    ("EUR", "€"),
    ("JPY", "¥"),
    ("GBP", "£"),
    ("AUD", "A$"),
    ("CAD", "C$"),
    ("CHF", "Fr"),
    ("CNY", "CN¥"),
    ("HKD", "HK$"),
    ("BDT", "৳"),
)

# ----- Budgets -----
BUDGET_WARNING_RATIO = Decimal("0.8")

# ----- Dashboard -----
RECENT_EXPENSE_COUNT = 5

# ----- Layout -----
SCREEN_WIDTH = 100
TEXT_INDENT = 5
TABLE_INDENT = 2
COLUMN_GAP = 2
LABEL_WIDTH = 16
BAR_WIDTH = 20
BAR_FILLED_CHAR = "#"
BAR_EMPTY_CHAR = "."

# ----- Keys -----
KEY_BACK = "B"
KEY_KEEP = "K"
KEY_EXIT = "E"
KEY_YES = "Y"
KEY_NO = "N"
KEY_CUSTOM_CURRENCY = "C"
