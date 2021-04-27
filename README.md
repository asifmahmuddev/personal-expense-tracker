# Personal Expense Tracker

A console expense tracker written in Python 3.9. It runs on the standard library alone, so there is nothing to install to use it. Record what you spend, sort it into categories, and set a monthly budget for each. It shows where the money goes: a dashboard, monthly and yearly reports, search, and CSV export.

```text
----------------------------------------------------------------------------------------------------
                                      Personal Expense Tracker
----------------------------------------------------------------------------------------------------
                                             Dashboard
                                             ---------

     Today           Monday, 26-04-2021
     This month      $1,625.030 across 13 expenses
     Last month      $1,471.130 across 12 expenses
     Daily average   $62.501 over 26 days
     Top category    Housing, $950.000
     Budgets         $1,606.280 of $1,790.000 used, 90%
     All time        $6,154.500 across 47 expenses

     Budget alerts
     -------------
     These budgets are 80% or more used this month.

  Category             Budget (USD)      Spent (USD)       Left (USD)  Used

  Food                      300.000          259.520           40.480  [#################...]  87%
  Housing                 1,000.000          950.000           50.000  [###################.]  95%
  Shopping                  200.000          214.980          -14.980  [####################] 107%

     Recent expenses
     ---------------

  ID  Date        Category          Description                                  Amount (USD)

  47  25-04-2021  Entertainment     Cinema ticket                                      12.500
  46  24-04-2021  Food              Weekly groceries                                   66.330
  45  23-04-2021  Shopping          Running shoes                                      64.990
  44  20-04-2021  Health            Vitamins                                           18.750
  43  19-04-2021  Utilities         Internet service                                   39.990
----------------------------------------------------------------------------------------------------
```

## Features

- **Expenses** — each has a date, an amount, a category, and a description; add, edit, and delete them.
- **Categories** — nine to start with; add your own, rename them, or delete one and move its expenses elsewhere.
- **Monthly budgets** — set a limit per category; the dashboard warns at 80% and shows how far over a category has gone.
- **Dashboard** — this month against last month, the daily average, the top category, budget use, and the latest expenses.
- **Monthly and yearly reports** — totals per category and per month, with a bar for each share of the total.
- **Search** — find expenses by keyword, category, date range, and amount range.
- **CSV export** — every expense in a file any spreadsheet can open.
- **Your currency** — USD by default; pick one of ten common currencies, including BDT, or define your own code and symbol.
- **Exact amounts** — money is kept as decimal numbers with three decimal places, never as floating point.
- **Saved automatically** — every change is written to a plain JSON file you can read and back up.
- **Careful input handling** — every field is validated and asked again until it is right, and `B` goes back from any of them.

## How the Numbers Are Worked Out

**Amounts** are exact decimals with three decimal places. An amount entered with more decimal places is rejected rather than rounded, so what you type is what is stored.

The **daily average** spreads a period's total over the days of it that have begun. For the current month that is the days so far, including today. For a past month it is the whole month, and a month still to come has no days counted yet.

The **share** bars show what part of the period's total each category, or each month of a year, accounts for.

**Budgets** are monthly and count only the expenses dated in that calendar month. `Left` is the budget minus what was spent, and goes negative once a category is over. A budget joins the dashboard's alerts once 80% of it is used; that threshold is `BUDGET_WARNING_RATIO` in `expense_tracker/config.py`.

## Screens

Starting the tracker brings up the main menu:

```text
----------------------------------------------------------------------------------------------------
                                      Personal Expense Tracker
----------------------------------------------------------------------------------------------------
                                             Main Menu
                                             ---------

     1. Dashboard
     2. Expenses
     3. Search expenses
     4. Monthly report
     5. Yearly report
     6. Budgets
     7. Categories
     8. Export to CSV
     9. Settings
     E. Exit
----------------------------------------------------------------------------------------------------
     Option (1-9, E):
```

Adding an expense. A blank date means today, and a category can be named by its number or its name:

```text
                                           Add an Expense
                                           --------------

     B goes back at any prompt.

     Date (DD-MM-YYYY, blank for today):
     Amount (USD): 18.4

     1. Food           2. Transport      3. Housing        4. Utilities      5. Health
     6. Entertainment  7. Shopping       8. Education      9. Other

     Category: food
     Description: Lunch with the team

     Expense #48 added.
```

A wrong answer is explained and asked again:

```text
     Date (DD-MM-YYYY, blank for today): 31-02-2021
     Enter a real date as DD-MM-YYYY, for example 25-02-2021.
     Date (DD-MM-YYYY, blank for today): 26-04-2021
     Amount (USD): 12.3456
     Enter an amount such as 12.5 or 1250.750: digits only, up to 3 decimal places, at most 999,999,999.999.
```

The monthly report compares the month with the one before and breaks it down by category:

```text
                                           Monthly Report
                                           --------------

     Month (MM-YYYY, blank for this month):

     Month           April 2021
     Spent           $1,625.030 across 13 expenses
     Daily average   $62.501 over 26 days
     Previous month  $1,471.130 in March 2021
     Change          $153.900 more than the previous month
     Largest         $950.000, #35 Rent for April

     By category
     -----------

  Category          Expenses      Spent (USD)  Share

  Housing                  1          950.000  [############........]  58%
  Food                     4          259.520  [###.................]  16%
  Shopping                 2          214.980  [###.................]  13%
  Utilities                2          108.290  [#...................]   7%
  Transport                1           45.000  [#...................]   3%
  Entertainment            2           28.490  [....................]   2%
  Health                   1           18.750  [....................]   1%
```

The yearly report does the same for each month of the year, then for each category.

Budget status for the current month. A category over its budget shows a negative `Left`:

```text
                                           Budget Status
                                           -------------

     Month           April 2021
     Budgeted        $1,790.000
     Spent           $1,606.280 in budgeted categories
     Over budget     1 category

  Category             Budget (USD)      Spent (USD)       Left (USD)  Used

  Food                      300.000          259.520           40.480  [#################...]  87%
  Transport                  80.000           45.000           35.000  [###########.........]  56%
  Housing                 1,000.000          950.000           50.000  [###################.]  95%
  Utilities                 150.000          108.290           41.710  [##############......]  72%
  Entertainment              60.000           28.490           31.510  [#########...........]  47%
  Shopping                  200.000          214.980          -14.980  [####################] 107%
```

A search by keyword and date range:

```text
                                          Search Expenses
                                          ---------------

     A blank answer matches anything, and B goes back.

     Keyword in the description: groceries

     1. Food           2. Transport      3. Housing        4. Utilities      5. Health
     6. Entertainment  7. Shopping       8. Education      9. Other

     Category (blank for any):
     From date (DD-MM-YYYY): 01-04-2021
     To date (DD-MM-YYYY):
     Minimum amount (USD):
     Maximum amount (USD):

  ID  Date        Category          Description                                  Amount (USD)

  46  24-04-2021  Food              Weekly groceries                                   66.330
  42  17-04-2021  Food              Weekly groceries                                   58.760
  39  10-04-2021  Food              Weekly groceries                                   71.950
  36  03-04-2021  Food              Weekly groceries                                   62.480

     4 expenses found, totaling $259.520.
```

The category list, with all-time totals and budgets:

```text
  No.  Category          Expenses      Spent (USD)     Budget (USD)

    1  Food                    15          955.630          300.000
    2  Transport                5          208.400           80.000
    3  Housing                  4        3,800.000        1,000.000
    4  Utilities                8          478.790          150.000
    5  Health                   3          103.750                -
    6  Entertainment            6          118.460           60.000
    7  Shopping                 4          339.470          200.000
    8  Education                1          120.000                -
    9  Other                    1           30.000                -

     9 categories, 6 with a monthly budget.
```

Settings, where the currency is chosen:

```text
                                              Settings
                                              --------

     Currency        USD ($)

     Currencies
     ----------

      1. USD $     2. EUR €     3. JPY ¥     4. GBP £     5. AUD A$    6. CAD C$    7. CHF Fr
      8. CNY CN¥   9. HKD HK$  10. BDT ৳

     Changing the currency changes only its label; saved amounts are not converted.

     Currency (1-10, C for custom):
```

## Project Structure

```text
personal-expense-tracker/
├── .venv/                      Virtual environment (not tracked)
├── data/                       Database expenses.json and exports/ (created by the application, not tracked)
│   └── expenses-sample.json    Sample expenses to copy to expenses.json
├── expense_tracker/            The application package
│   ├── __init__.py
│   ├── __main__.py             Entry point for python -m expense_tracker
│   ├── app.py                  The menus and the flows that change the data
│   ├── config.py               Every constant in one place (files, formats, limits, defaults, layout, keys)
│   ├── console.py              Screen layout and validated line input
│   ├── fields.py               Parsing, validation, and formatting of dates, amounts, and text
│   ├── models.py               Expense, Settings, and the summary records
│   ├── storage.py              Saving and loading the data file, and CSV export
│   ├── tracker.py              Expenses, categories, budgets, and summaries — no I/O
│   └── ui.py                   Every screen
├── tests/                      unittest suite
│   ├── __init__.py
│   ├── test_app.py             Menu flows, from scripted answers to the saved file
│   ├── test_console.py         Bars, tables, and prompts
│   ├── test_fields.py          Field parsing and formatting
│   ├── test_storage.py         Save, load, damaged files, and CSV export
│   └── test_tracker.py         Expenses, search, categories, budgets, and summaries
├── .gitattributes              Line-ending and diff rules for Git
├── .gitignore                  Bytecode, virtual environment, coverage output, save data, editor, and OS files
├── LICENSE                     Apache License 2.0
├── README.md                   This file
└── requirements.txt            Pinned development tools
```

Dependencies flow in one direction: `tracker` holds the rules and knows nothing of screens or files, `storage` turns a tracker into a file and back, `console` draws and reads but knows nothing of expenses, `ui` uses `console` to show what `tracker` holds, and `app` strings those into flows.

Every screen is laid out inside one shared width. `SCREEN_WIDTH` in `expense_tracker/config.py` sets how wide the rules, banners, and tables are. Each table column is as wide as the longest value its field accepts, so a description or category name is never cut short.

## Requirements

- Python 3.9.4 is all the tracker needs to run; it uses only the standard library.
- `requirements.txt` is for development only. It lists flake8 and its plugins, which check the code, and coverage, which shows how much of the code the tests run. They are pinned to exact versions that are compatible with each other and with Python 3.9.4. Keep the pip that comes with Python 3.9.4 rather than upgrading it.

## Setup

From the project root, create a virtual environment with Python 3.9.4:

```sh
python -m venv .venv
```

To run the linter and coverage as well, install the development tools into it:

```sh
.venv/Scripts/python -m pip install -r requirements.txt
```

On Linux or macOS the interpreter is `.venv/bin/python` instead of `.venv/Scripts/python`.

## How to Use

Run the tracker from the project root:

```sh
.venv/Scripts/python -m expense_tracker
```

It keeps everything in the project's `data` folder and creates that folder when it is missing.

| Key | Action                                                                      |
|-----|-----------------------------------------------------------------------------|
| `1` | Dashboard — this month at a glance, budget alerts, and the latest expenses  |
| `2` | Expenses — list, add, edit, delete                                          |
| `3` | Search expenses by keyword, category, date range, or amount range           |
| `4` | Monthly report — totals by category, compared with the month before         |
| `5` | Yearly report — totals by month and by category                             |
| `6` | Budgets — status this month, set a monthly budget, remove one               |
| `7` | Categories — list, add, rename, delete                                      |
| `8` | Export every expense to a CSV file in `data/exports`                        |
| `9` | Settings — the currency                                                     |
| `E` | Exit                                                                        |

`B` goes back from any question, and from a submenu to the main menu. While editing, `K` keeps a field as it is, and in the search screen a blank answer matches anything. Letter keys are case-insensitive.

Dates are entered as `DD-MM-YYYY`, for example `25-02-2021`; a new expense with a blank date is dated today. Reports ask for a month as `MM-YYYY` or a year as `YYYY`, and a blank answer means the current one. A category can be named by its number in the list or by its name, so `1` and `food` pick the same one. An expense is picked by its ID, with or without the `#`.

| Field           | Accepts                                                                           |
|-----------------|-----------------------------------------------------------------------------------|
| Date            | A real date from 1900 up to today                                                 |
| Amount          | More than 0 and up to 999,999,999.999, with up to 3 decimal places and no commas  |
| Monthly budget  | The same as an amount                                                             |
| Description     | 3 to 40 printable characters                                                      |
| Category name   | 2 to 16 printable characters with at least one letter, unique ignoring case       |
| Categories      | 1 to 30                                                                           |
| Currency code   | 3 letters, stored in capitals                                                     |
| Currency symbol | 1 to 3 characters without spaces                                                  |

Changing the currency changes only how amounts are labeled; it does not convert them. The tracker reads and writes UTF-8, so symbols such as `€` and `৳` work, as long as the terminal's font has them.

## Save Data

Everything is stored in `data/expenses.json` inside the project folder. It is rewritten after every change, through a temporary file, so quitting at any point is safe. Delete it to start fresh with the default categories and USD.

```json
{
    "settings": {
        "currency_code": "USD",
        "currency_symbol": "$"
    },
    "categories": [
        "Food",
        "Transport"
    ],
    "budgets": {
        "Food": "300.000"
    },
    "next_expense_id": 3,
    "expenses": [
        {
            "id": 1,
            "date": "03-01-2021",
            "category": "Food",
            "description": "Weekly groceries",
            "amount": "64.320"
        },
        {
            "id": 2,
            "date": "07-01-2021",
            "category": "Transport",
            "description": "Monthly bus pass",
            "amount": "45.000"
        }
    ]
}
```

Dates are stored as `DD-MM-YYYY`, and amounts are stored as text with three decimal places so they stay exact. Expense IDs are never reused, even after a deletion.

If the file is damaged, the tracker names the record and field at fault, then exits without changing the file. Fix the record or move the file away, then start again.

`data/expenses-sample.json` ships with this repository as sample data: expenses across several months, with budgets on most categories. Copy it to `data/expenses.json` to start with it loaded:

```sh
cp data/expenses-sample.json data/expenses.json
```

`8` on the main menu writes every expense, oldest first, to a file in `data/exports` named for the day as `expenses-DD-MM-YYYY.csv`. A second export on the same day asks before replacing it. The columns are `ID`, `Date`, `Category`, `Description`, `Amount`, and `Currency`, with dates as `DD-MM-YYYY` and amounts without thousands separators.

## Development

Run the tests and the linter from the project root:

```sh
.venv/Scripts/python -m unittest
.venv/Scripts/python -m flake8 --max-line-length 160 expense_tracker tests
```

To see how much of the code the tests run, and which lines they miss:

```sh
.venv/Scripts/python -m coverage run --source expense_tracker -m unittest
.venv/Scripts/python -m coverage report --show-missing
```

## License

Licensed under the [Apache License 2.0](LICENSE).
