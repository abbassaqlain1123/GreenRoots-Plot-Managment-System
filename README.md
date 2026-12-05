# GreenRoots Allotment Management System

CPS7002 Software Design and Development – Assessment 2

A console (menu-driven) Python application that helps the GreenRoots Community
Association manage its allotment sites, plots, plot holders, maintenance charges
and payments. All data is stored in memory using Python objects, dictionaries,
lists and sets. The app does not use a database.

## How to run

1. Open this folder in PyCharm.
2. Use Python 3.12 or newer.
3. Run `main.py`.

The app loads some made-up sample data when it starts, so there is something to try straight away.

## How to run the tests

From the project folder:

```
python -m unittest -v
```

## Project structure

| File | Purpose |
|---|---|
| `main.py` | Starts the application |
| `models.py` | Main classes: Person, SiteManager, PlotHolder, StandardMember, ConcessionaryMember, Plot, AllotmentSite, Allocation |
| `system.py` | AllotmentSystem: stores the data and applies the business rules |
| `menu.py` | Text menu (user interface only) |
| `validation.py` | Helper functions that check user input |
| `exceptions.py` | Custom error classes |
| `sample_data.py` | Example records loaded at start-up |
| `tests/` | Unit tests |

## Libraries used

Only the libraries allowed by the brief are used: `enum` and `unittest`.
Dates are stored as text in the form `YYYY-MM-DD` and checked by `validation.check_date()`,
because `datetime` is not on the brief's list of allowed libraries.

## Allocation rules

- Only a vacant plot can be allocated.
- One plot holder can hold at most 2 plots (`PlotHolder.MAX_PLOTS`).
- A plot holder or site with allocated plots cannot be removed until the allocations are removed.

## Development progress

- [x] Day 1 – Sites, plots, plot holders (add, view, update, remove), menu, tests
- [x] Day 2 – Plot allocation and allocation rules
- [ ] Day 3 – Maintenance charges, payments and receipts
- [ ] Day 4 – Reports, announcements and final testing
