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
| `billing.py` | MaintenanceCharge, OneOffPayment, InstalmentPayment, PaymentProcessor (simulated) and Receipt |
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

## Charging rules (per plot, per year)

| Part | Rule | Reason |
|---|---|---|
| Plot rent | plot size (m²) × £0.40 | Bigger plots use more land |
| Concession | 50% off the plot rent for concessionary members | Keeps allotments affordable for seniors, students and unemployed members |
| Facilities levy | £5.00 per shared facility at the site | Pays for the upkeep of water taps, sheds, compost areas, etc. |
| **Total** | rent − concession + levy | |

- One charge per plot per year. Only allocated plots can be charged.
- Payment plans: one-off, or 2 to 4 instalments. The last instalment pays whatever is left, so no pennies are lost to rounding.
- The plan cannot be changed after payments have started.
- A plot holder who still owes money cannot be removed.

## Payments

- Payments are **simulated**. No real bank is contacted.
- Methods: cash, card, bank transfer. Card numbers must have 16 digits, and only the **last 4 digits are stored** (data protection).
- For testing, a card number ending in `0000` is declined. Nothing is recorded when a payment fails.
- Every successful payment gets a transaction reference (e.g. `TXN0001`) and a receipt.

## Development progress

- [x] Day 1 – Sites, plots, plot holders (add, view, update, remove), menu, tests
- [x] Day 2 – Plot allocation and allocation rules
- [x] Day 3 – Maintenance charges, payments and receipts
- [ ] Day 4 – Reports, announcements and final testing
