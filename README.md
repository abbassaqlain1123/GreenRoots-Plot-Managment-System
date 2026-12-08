# GreenRoots Allotment Management System

CPS7002 Software Design and Development – Assessment 2

**Author:** Saqlain Abbas

A Python application with a simple Tkinter window (and a text menu) that helps the GreenRoots Community
Association manage its allotment sites, plots, plot holders, maintenance charges
and payments, with reports for the site manager and announcements for each site.
All data is stored in memory using Python objects, dictionaries, lists and sets.
The app does not use a database.

## How to run

1. Open this folder in PyCharm.
2. Use Python 3.12 or newer (with Tkinter, which comes with the normal Windows installer).
3. Run `main.py` to open the **window (GUI)**.
4. Or run `console.py` to use the **text menu** instead.

The app loads some made-up sample data when it starts, so there is something to try straight away.

### Using the window

- Each tab is one part of the system: Sites, Plots, Plot holders, Allocations,
  Charges and payments, Reports, Announcements.
- Click a button. If it needs information, a small form opens. IDs are chosen from drop-down lists.
- Results are shown in the big box at the bottom.
- Mistakes (e.g. a wrong date) are shown in an error pop-up, and nothing is changed.

## How to run the tests

From the project folder:

```
python -m unittest -v
```

119 tests at three levels:

| Level | Examples |
|---|---|
| Class | Validation in `Plot`, `Person`, `Announcement`; charge calculation in `MaintenanceCharge` |
| Component | Rules in `AllotmentSystem` (allocations, payments) and the text produced by `ReportGenerator` |
| Application | `TestWholeApplication` runs the real text menu with typed answers, and `test_gui.py` runs the real window with filled-in forms, both using `unittest.mock` |

The GUI tests are skipped automatically if a Tkinter window cannot be opened on the computer.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | Starts the application with the window (GUI) |
| `console.py` | Starts the application with the text menu |
| `gui.py` | Tkinter window: tabs, buttons, pop-up forms (user interface only) |
| `models.py` | Main classes: Person, SiteManager, PlotHolder, StandardMember, ConcessionaryMember, Plot, AllotmentSite, Allocation, Announcement |
| `billing.py` | MaintenanceCharge, OneOffPayment, InstalmentPayment, PaymentProcessor (simulated) and Receipt |
| `system.py` | AllotmentSystem: stores the data and applies the business rules |
| `reports.py` | ReportGenerator: read-only reports for the site manager |
| `menu.py` | Text menu (user interface only) |
| `validation.py` | Helper functions that check user input |
| `exceptions.py` | Custom error classes |
| `sample_data.py` | Example records loaded at start-up |
| `tests/` | Unit and application tests (one file per development day) |

## Libraries used

Only the libraries allowed by the brief are used: `tkinter`, `enum` and `unittest` (including `unittest.mock`).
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

## Reports (menu option 6)

1. Overall summary: number of sites, plots, occupied/vacant, holders, charges, payments, outstanding
2. Summary for one site: manager, facilities, plots, holders, money, latest announcements
3. Occupied and vacant plots
4. Plot holders and their allocations
5. Charges and payment history
6. Outstanding balances (biggest debt first)

## Announcements (menu option 7)

Each announcement belongs to one site and has a title, description, publication date
(`YYYY-MM-DD`) and type: Maintenance, Event, Facility closure or Other.
Announcements are shown newest first. Removing a site also removes its announcements.

## Development progress

- [x] Day 1 – Sites, plots, plot holders (add, view, update, remove), menu, tests
- [x] Day 2 – Plot allocation and allocation rules
- [x] Day 3 – Maintenance charges, payments and receipts
- [x] Day 4 – Reports, announcements and final testing
- [x] Day 5 – Simple Tkinter window (GUI) using the same AllotmentSystem, plus GUI tests
