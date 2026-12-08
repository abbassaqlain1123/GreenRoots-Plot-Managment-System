"""
gui.py
A simple Tkinter window for the GreenRoots Allotment System (Day 5).

- One tab for each part of the system, with a button for each action.
- Results are shown in the big text box at the bottom.
- Forms open in small pop-up windows. IDs are picked from drop-down lists.
- Errors are shown in a pop-up message, so a mistake never closes the app.

The GUI only calls AllotmentSystem and ReportGenerator, exactly like the
text menu does, so no business rules are repeated here.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText

from billing import MaintenanceCharge, PaymentMethod
from exceptions import GreenRootsError
from models import ConcessionaryMember, AnnouncementType
from reports import ReportGenerator

LINE = "-" * 70

# The only colours used: blue, black and white
BLUE = "#1f4fa3"
DARK_BLUE = "#0d2b66"
BLACK = "#000000"
WHITE = "#ffffff"

SITE_HEADER = f"{'ID':<6} {'Name':<24} {'Location':<18} {'Plots':>5}"
PLOT_HEADER = f"{'ID':<6} {'Site':<6} {'Size (m2)':>9}  {'Location':<18} {'Status':<9} Holder"
HOLDER_HEADER = f"{'ID':<6} {'Name':<20} {'Type':<14} {'Phone':<15} Email"
ALLOCATION_HEADER = f"{'ID':<6} {'Holder':<7} {'Name':<20} {'Plot':<6} {'Site':<6} Date"
CHARGE_HEADER = (f"{'ID':<6} {'Year':<5} {'Holder':<6} {'Name':<18} {'Plot':<6} "
                 f"{'Total':>8}  {'Paid':>8}  {'Owed':>8}  Status")
PAYMENT_HEADER = (f"{'Ref':<8} {'Date':<11} {'Holder':<6} {'Charge':<6} {'Type':<18} "
                  f"{'Method':<17} {'Amount':>9}")
ANNOUNCEMENT_HEADER = f"{'ID':<6} {'Site':<6} {'Date':<11} {'Type':<17} Title"

MEMBER_TYPES = ["Standard", "Concessionary"]
PAYMENT_METHODS = {"Cash": PaymentMethod.CASH, "Card": PaymentMethod.CARD,
                   "Bank transfer": PaymentMethod.BANK_TRANSFER}
ANNOUNCEMENT_TYPES = {kind.value: kind for kind in AnnouncementType}
PLANS = {"One-off payment": 1, "2 instalments": 2, "3 instalments": 3, "4 instalments": 4}
KEEP_PLOT = "Keep the current plot"


def make_table(header, rows):
    if not rows:
        return "Nothing to show."
    return "\n".join([header, LINE] + [str(row) for row in rows])


def get_id(choice):
    """Drop-down items look like 'S001 - Oakfield Allotments'. Return just 'S001'."""
    return choice.split(" - ")[0].strip()


def blend(start, end, fraction):
    """Mix two colours like '#000000' and '#1f4fa3'. fraction 0 = start, 1 = end."""
    start_rgb = [int(start[i:i + 2], 16) for i in (1, 3, 5)]
    end_rgb = [int(end[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(s + (e - s) * fraction) for s, e in zip(start_rgb, end_rgb)]
    return "#" + "".join(f"{value:02x}" for value in mixed)


def apply_style(root):
    """Blue, black and white look for all the ttk widgets."""
    style = ttk.Style(root)
    style.theme_use("clam")                 # this theme allows our own colours
    root.configure(background=WHITE)
    style.configure(".", background=WHITE, foreground=BLACK)
    style.configure("TFrame", background=WHITE)
    style.configure("TLabel", background=WHITE, foreground=BLACK)
    style.configure("Bold.TLabel", font=("Helvetica", 10, "bold"))
    style.configure("TButton", background=BLUE, foreground=WHITE, bordercolor=BLUE,
                    lightcolor=BLUE, darkcolor=BLUE, padding=(8, 6), font=("Helvetica", 10))
    style.map("TButton", background=[("pressed", BLACK), ("active", DARK_BLUE)],
              lightcolor=[("active", DARK_BLUE)], darkcolor=[("active", DARK_BLUE)])
    style.configure("TNotebook", background=WHITE, bordercolor=BLUE)
    style.configure("TNotebook.Tab", background=WHITE, foreground=BLACK, bordercolor=BLUE,
                    lightcolor=WHITE, padding=(12, 6), font=("Helvetica", 10))
    style.map("TNotebook.Tab", background=[("selected", BLUE)], foreground=[("selected", WHITE)],
              lightcolor=[("selected", BLUE)])
    style.configure("TEntry", fieldbackground=WHITE, foreground=BLACK, bordercolor=BLUE)
    style.configure("TCombobox", fieldbackground=WHITE, background=WHITE, foreground=BLACK,
                    bordercolor=BLUE, arrowcolor=BLUE)
    style.map("TCombobox", fieldbackground=[("readonly", WHITE)], foreground=[("readonly", BLACK)],
              selectbackground=[("readonly", WHITE)], selectforeground=[("readonly", BLACK)])


class Banner(tk.Canvas):
    """The picture at the top of the window: a band that fades from black to blue,
    the title in white, and a small white line drawing of allotment plots.
    It is drawn with Canvas shapes, so no image file is needed."""

    HEIGHT = 100

    def __init__(self, parent):
        super().__init__(parent, height=self.HEIGHT, highlightthickness=0, background=BLACK)
        self.bind("<Configure>", lambda event: self.draw())   # redraw when the window is resized

    def draw(self):
        self.delete("all")
        width = max(self.winfo_width(), 1)

        # 1. Background fading from black (left) to blue (right)
        for x in range(0, width, 2):
            self.create_line(x, 0, x, self.HEIGHT, width=2, fill=blend(BLACK, BLUE, x / width))

        # 2. Title and the site manager's name
        self.create_text(28, 40, anchor="w", text="GreenRoots Allotment System",
                         fill=WHITE, font=("Helvetica", 22, "bold"))
        self.create_text(30, 74, anchor="w", text="Site manager: Saqlain Abbas",
                         fill=WHITE, font=("Helvetica", 11))

        # 3. A small drawing of allotment plots on the right
        if width < 760:
            return
        left = width - 330
        self.create_oval(left + 268, 12, left + 292, 36, outline=WHITE, width=2)      # sun
        for row, top in enumerate([30, 60]):
            for column in range(4):
                x = left + column * 62 + row * 14
                self.create_rectangle(x, top, x + 54, top + 22, outline=WHITE, width=2)
                for plant in range(3):                                               # small plants
                    plant_x = x + 12 + plant * 15
                    self.create_line(plant_x, top + 17, plant_x, top + 7, fill=WHITE, width=2)
                    self.create_line(plant_x, top + 10, plant_x - 4, top + 6, fill=WHITE)
                    self.create_line(plant_x, top + 10, plant_x + 4, top + 6, fill=WHITE)
        self.create_line(left - 10, 92, width - 14, 92, fill=WHITE, width=2)            # ground


class FormDialog:
    """A small pop-up form.

    fields is a list of (label, default value, choices).
    choices = None gives a text box. A list gives a drop-down.
    After the window closes, self.result is the list of answers,
    or None if the user pressed Cancel.
    """

    def __init__(self, parent, title, fields):
        self.result = None
        self.window = tk.Toplevel(parent)
        self.window.configure(background=WHITE)
        self.window.title(title)
        self.window.transient(parent)
        self.window.resizable(False, False)
        self.window.geometry(f"+{parent.winfo_rootx() + 150}+{parent.winfo_rooty() + 120}")

        self.inputs = []
        for row, (label, default, choices) in enumerate(fields):
            ttk.Label(self.window, text=label + ":").grid(row=row, column=0, sticky="w", padx=10, pady=4)
            if choices:
                box = ttk.Combobox(self.window, values=choices, state="readonly", width=45)
                box.set(default if default in choices else choices[0])
            else:
                box = ttk.Entry(self.window, width=48)
                box.insert(0, default)
            box.grid(row=row, column=1, padx=10, pady=4)
            self.inputs.append(box)

        buttons = ttk.Frame(self.window)
        buttons.grid(row=len(fields), column=0, columnspan=2, pady=10)
        ttk.Button(buttons, text="OK", command=self.ok).pack(side="left", padx=5)
        ttk.Button(buttons, text="Cancel", command=self.window.destroy).pack(side="left", padx=5)
        self.window.bind("<Return>", lambda event: self.ok())
        self.window.bind("<Escape>", lambda event: self.window.destroy())

        self.inputs[0].focus_set()
        self.window.grab_set()            # the user must finish this form first
        parent.wait_window(self.window)

    def ok(self):
        self.result = [box.get().strip() for box in self.inputs]
        self.window.destroy()


class GreenRootsGUI:

    def __init__(self, root, system):
        self.root = root
        self.system = system
        self.reports = ReportGenerator(system)
        self.actions = {}                 # "Tab: Button" -> method (used by the tests)

        root.title("GreenRoots Allotment System")
        root.geometry("1020x760")
        apply_style(root)
        Banner(root).pack(fill="x")

        notebook = ttk.Notebook(root)
        notebook.pack(fill="x", padx=10, pady=(10, 0))
        self.add_tab(notebook, "Sites", [
            ("Add site", self.add_site), ("View all sites", self.view_sites),
            ("Site details", self.site_details), ("Update site", self.update_site),
            ("Remove site", self.remove_site), ("Add facility", self.add_facility),
            ("Remove facility", self.remove_facility)])
        self.add_tab(notebook, "Plots", [
            ("Add plot", self.add_plot), ("View all plots", self.view_plots),
            ("Plots in a site", self.view_site_plots), ("Update plot", self.update_plot),
            ("Remove plot", self.remove_plot)])
        self.add_tab(notebook, "Plot holders", [
            ("Add plot holder", self.add_holder), ("View all plot holders", self.view_holders),
            ("Search by name", self.search_holders), ("Update plot holder", self.update_holder),
            ("Remove plot holder", self.remove_holder)])
        self.add_tab(notebook, "Allocations", [
            ("Allocate a plot", self.allocate_plot), ("View all allocations", self.view_allocations),
            ("View vacant plots", self.view_vacant_plots), ("A plot holder's plots", self.holder_plots),
            ("Change allocation", self.change_allocation), ("Remove allocation", self.remove_allocation)])
        self.add_tab(notebook, "Charges and payments", [
            ("Charging rules", self.charging_rules), ("Create charge", self.create_charge),
            ("Charges for all plots", self.create_charges_for_year), ("View all charges", self.view_charges),
            ("Charge breakdown", self.charge_breakdown), ("Change payment plan", self.change_plan),
            ("Make a payment", self.make_payment), ("Plot holder account", self.holder_account),
            ("Print receipt", self.print_receipt)])
        self.add_tab(notebook, "Reports", [
            ("Overall summary", self.report_overall), ("Summary for one site", self.report_site),
            ("Occupied and vacant plots", self.report_plots), ("Plot holders", self.report_holders),
            ("Charges and payments", self.report_charges), ("Outstanding balances", self.report_outstanding)])
        self.add_tab(notebook, "Announcements", [
            ("Add announcement", self.add_announcement), ("View all", self.view_announcements),
            ("Read for a site", self.read_site_announcements), ("Update announcement", self.update_announcement),
            ("Remove announcement", self.remove_announcement)])

        ttk.Label(root, text="Results", style="Bold.TLabel").pack(anchor="w", padx=10, pady=(10, 2))
        self.output = ScrolledText(root, height=22, font="TkFixedFont", wrap="none",
                                   background=WHITE, foreground=BLACK, relief="solid", borderwidth=1,
                                   highlightthickness=1, highlightbackground=BLUE, highlightcolor=BLUE)
        self.output.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.show(self.reports.overall_summary())

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def add_tab(self, notebook, title, buttons):
        frame = ttk.Frame(notebook, padding=8)
        notebook.add(frame, text=title)
        for column in range(4):
            frame.columnconfigure(column, weight=1)      # 4 equal columns of buttons
        for index, (label, action) in enumerate(buttons):
            ttk.Button(frame, text=label, command=lambda a=action: self.run(a)).grid(
                row=index // 4, column=index % 4, padx=4, pady=4, sticky="ew")
            self.actions[f"{title}: {label}"] = action

    def run(self, action):
        """Run a button's action. Any rule broken by the user is shown in a pop-up."""
        try:
            action()
        except GreenRootsError as error:
            messagebox.showerror("Error", str(error), parent=self.root)

    def show(self, text):
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)

    def ask(self, title, fields):
        return FormDialog(self.root, title, fields).result

    def pick(self, title, label, choices):
        """Ask for one item from a drop-down. Returns its ID, or None if cancelled."""
        answers = self.ask(title, [(label, "", choices)])
        return None if answers is None else get_id(answers[0])

    def confirm(self, question):
        return messagebox.askyesno("Please confirm", question, parent=self.root)

    # Drop-down lists of the current records
    def site_choices(self):
        return [f"{site.site_id} - {site.name}" for site in self.system.list_sites()]

    def plot_choices(self, plots):
        return [f"{plot.plot_id} - {plot.site_id}, {plot.location} ({plot.size:.0f} m2)" for plot in plots]

    def holder_choices(self):
        return [f"{holder.person_id} - {holder.name}" for holder in self.system.list_plot_holders()]

    def allocation_choices(self):
        return [f"{a.allocation_id} - {a.holder.name}, plot {a.plot.plot_id}"
                for a in self.system.list_allocations()]

    def charge_choices(self, unpaid_only=False):
        return [f"{c.charge_id} - {c.holder.name}, plot {c.plot_id}, {c.year} ({c.get_status().value})"
                for c in self.system.list_charges() if not (unpaid_only and c.is_paid())]

    def payment_choices(self):
        return [f"{p.reference} - {p.charge.holder.name}, £{p.amount:.2f}" for p in self.system.list_payments()]

    def announcement_choices(self):
        return [f"{a.announcement_id} - {a.title}" for a in self.system.list_announcements()]

    # ------------------------------------------------------------------
    # Sites
    # ------------------------------------------------------------------

    def add_site(self):
        answers = self.ask("Add site", [
            ("Site name", "", None), ("Location", "", None), ("Description (optional)", "", None),
            ("Manager name", "", None), ("Manager phone", "", None), ("Manager email", "", None)])
        if answers is None:
            return
        site = self.system.add_site(*answers)
        self.show(f"Site added with ID {site.site_id}.\n\n" + make_table(SITE_HEADER, self.system.list_sites()))

    def view_sites(self):
        self.show(make_table(SITE_HEADER, self.system.list_sites()))

    def site_details(self):
        site_id = self.pick("Site details", "Site", self.site_choices())
        if site_id:
            self.show(self.reports.site_summary(site_id))

    def update_site(self):
        site_id = self.pick("Update site", "Site", self.site_choices())
        if not site_id:
            return
        site = self.system.get_site(site_id)
        manager = site.manager
        answers = self.ask(f"Update {site.site_id}", [
            ("Site name", site.name, None), ("Location", site.location, None),
            ("Description", site.description, None), ("Manager name", manager.name, None),
            ("Manager phone", manager.phone, None), ("Manager email", manager.email, None)])
        if answers is None:
            return
        name, location, description, manager_name, manager_phone, manager_email = answers
        self.system.update_site(site.site_id, name, location, description)
        if [manager_name, manager_phone, manager_email] != [manager.name, manager.phone, manager.email]:
            self.system.change_site_manager(site.site_id, manager_name, manager_phone, manager_email)
        self.show("Site updated.\n\n" + self.reports.site_summary(site.site_id))

    def remove_site(self):
        site_id = self.pick("Remove site", "Site", self.site_choices())
        if not site_id:
            return
        site = self.system.get_site(site_id)
        if self.confirm(f"Remove '{site.name}' and its {site.count_plots()} plot(s)?"):
            self.system.remove_site(site.site_id)
            self.show("Site removed.\n\n" + make_table(SITE_HEADER, self.system.list_sites()))

    def add_facility(self):
        answers = self.ask("Add facility", [("Site", "", self.site_choices()),
                                            ("Facility name (e.g. Tool shed)", "", None)])
        if answers is None:
            return
        self.system.add_facility(get_id(answers[0]), answers[1])
        self.show("Facility added.\n\n" + self.reports.site_summary(get_id(answers[0])))

    def remove_facility(self):
        site_id = self.pick("Remove facility", "Site", self.site_choices())
        if not site_id:
            return
        site = self.system.get_site(site_id)
        if not site.facilities:
            self.show(f"{site.name} has no facilities.")
            return
        answers = self.ask("Remove facility", [("Facility", "", sorted(site.facilities))])
        if answers is not None:
            self.system.remove_facility(site.site_id, answers[0])
            self.show("Facility removed.\n\n" + self.reports.site_summary(site.site_id))

    # ------------------------------------------------------------------
    # Plots
    # ------------------------------------------------------------------

    def add_plot(self):
        answers = self.ask("Add plot", [("Site", "", self.site_choices()),
                                        ("Size in square metres", "", None),
                                        ("Location in the site (e.g. Row A, No. 3)", "", None)])
        if answers is None:
            return
        plot = self.system.add_plot(get_id(answers[0]), answers[1], answers[2])
        self.show(f"Plot {plot.plot_id} added.\n\n" + make_table(PLOT_HEADER, self.system.list_plots()))

    def view_plots(self):
        self.show(make_table(PLOT_HEADER, self.system.list_plots()))

    def view_site_plots(self):
        site_id = self.pick("Plots in a site", "Site", self.site_choices())
        if site_id:
            self.show(make_table(PLOT_HEADER, self.system.list_plots_for_site(site_id)))

    def update_plot(self):
        plot_id = self.pick("Update plot", "Plot", self.plot_choices(self.system.list_plots()))
        if not plot_id:
            return
        plot = self.system.get_plot(plot_id)
        answers = self.ask(f"Update {plot.plot_id}", [("Size in square metres", str(plot.size), None),
                                                     ("Location in the site", plot.location, None)])
        if answers is not None:
            self.system.update_plot(plot.plot_id, answers[0], answers[1])
            self.show("Plot updated.\n\n" + make_table(PLOT_HEADER, self.system.list_plots()))

    def remove_plot(self):
        plot_id = self.pick("Remove plot", "Plot", self.plot_choices(self.system.list_plots()))
        if plot_id and self.confirm(f"Remove plot {plot_id}?"):
            self.system.remove_plot(plot_id)
            self.show("Plot removed.\n\n" + make_table(PLOT_HEADER, self.system.list_plots()))

    # ------------------------------------------------------------------
    # Plot holders
    # ------------------------------------------------------------------

    def add_holder(self):
        answers = self.ask("Add plot holder", [
            ("Member type", "Standard", MEMBER_TYPES), ("Full name", "", None), ("Phone", "", None),
            ("Email", "", None), ("Address", "", None),
            ("Concession type (concessionary only)", "", list(ConcessionaryMember.CONCESSION_TYPES))])
        if answers is None:
            return
        member_type, name, phone, email, address, concession_type = answers
        holder = self.system.add_plot_holder(member_type, name, phone, email, address, concession_type)
        self.show(f"Plot holder added with ID {holder.person_id}.\n\n"
                  + make_table(HOLDER_HEADER, self.system.list_plot_holders()))

    def view_holders(self):
        self.show(make_table(HOLDER_HEADER, self.system.list_plot_holders()))

    def search_holders(self):
        answers = self.ask("Search plot holders", [("Name (or part of it)", "", None)])
        if answers is not None:
            self.show(make_table(HOLDER_HEADER, self.system.search_plot_holders(answers[0])))

    def update_holder(self):
        holder_id = self.pick("Update plot holder", "Plot holder", self.holder_choices())
        if not holder_id:
            return
        holder = self.system.get_plot_holder(holder_id)
        answers = self.ask(f"Update {holder.person_id}", [
            ("Full name", holder.name, None), ("Phone", holder.phone, None),
            ("Email", holder.email, None), ("Address", holder.address, None)])
        if answers is not None:
            self.system.update_plot_holder(holder.person_id, *answers)
            self.show("Plot holder updated.\n\n" + make_table(HOLDER_HEADER, self.system.list_plot_holders()))

    def remove_holder(self):
        holder_id = self.pick("Remove plot holder", "Plot holder", self.holder_choices())
        if holder_id and self.confirm(f"Remove plot holder {holder_id}?"):
            self.system.remove_plot_holder(holder_id)
            self.show("Plot holder removed.\n\n" + make_table(HOLDER_HEADER, self.system.list_plot_holders()))

    # ------------------------------------------------------------------
    # Allocations
    # ------------------------------------------------------------------

    def allocate_plot(self):
        vacant = self.system.list_vacant_plots()
        if not vacant:
            self.show("There are no vacant plots at the moment.")
            return
        answers = self.ask("Allocate a plot", [("Plot holder", "", self.holder_choices()),
                                               ("Vacant plot", "", self.plot_choices(vacant)),
                                               ("Allocation date (YYYY-MM-DD)", "", None)])
        if answers is None:
            return
        allocation = self.system.allocate_plot(get_id(answers[0]), get_id(answers[1]), answers[2])
        self.show(f"Plot {allocation.plot.plot_id} allocated to {allocation.holder.name} "
                  f"(allocation {allocation.allocation_id}).\n\n"
                  + make_table(ALLOCATION_HEADER, self.system.list_allocations()))

    def view_allocations(self):
        self.show(make_table(ALLOCATION_HEADER, self.system.list_allocations()))

    def view_vacant_plots(self):
        self.show("Vacant plots:\n\n" + make_table(PLOT_HEADER, self.system.list_vacant_plots()))

    def holder_plots(self):
        holder_id = self.pick("A plot holder's plots", "Plot holder", self.holder_choices())
        if not holder_id:
            return
        holder = self.system.get_plot_holder(holder_id)
        self.show(f"{holder.name} has {len(holder.plot_ids)} of {holder.MAX_PLOTS} allowed plots.\n\n"
                  + make_table(ALLOCATION_HEADER, self.system.list_allocations_for_holder(holder_id)))

    def change_allocation(self):
        allocation_id = self.pick("Change allocation", "Allocation", self.allocation_choices())
        if not allocation_id:
            return
        allocation = self.system.get_allocation(allocation_id)
        plots = [KEEP_PLOT] + self.plot_choices(self.system.list_vacant_plots())
        answers = self.ask(f"Change {allocation.allocation_id}", [
            ("Move to plot", KEEP_PLOT, plots),
            ("Allocation date (YYYY-MM-DD)", allocation.allocation_date, None)])
        if answers is None:
            return
        new_plot_id = "" if answers[0] == KEEP_PLOT else get_id(answers[0])
        self.system.change_allocation(allocation.allocation_id, new_plot_id, answers[1])
        self.show("Allocation updated.\n\n" + make_table(ALLOCATION_HEADER, self.system.list_allocations()))

    def remove_allocation(self):
        allocation_id = self.pick("Remove allocation", "Allocation", self.allocation_choices())
        if allocation_id and self.confirm(f"End allocation {allocation_id}? The plot will become vacant."):
            self.system.remove_allocation(allocation_id)
            self.show("Allocation removed. The plot is now vacant.\n\n"
                      + make_table(ALLOCATION_HEADER, self.system.list_allocations()))

    # ------------------------------------------------------------------
    # Charges and payments
    # ------------------------------------------------------------------

    def charging_rules(self):
        self.show(
            "Yearly maintenance charge for each plot:\n"
            f"  Plot rent        = plot size (m2) x £{MaintenanceCharge.RATE_PER_SQ_METRE:.2f}\n"
            f"  Concession       = {ConcessionaryMember.DISCOUNT_RATE:.0%} off the plot rent "
            "for concessionary members\n"
            f"  Facilities levy  = £{MaintenanceCharge.LEVY_PER_FACILITY:.2f} for each shared facility at the site\n"
            "  Total            = plot rent - concession + facilities levy\n\n"
            f"Payment plans: one-off, or 2 to {MaintenanceCharge.MAX_INSTALMENTS} instalments.")

    def create_charge(self):
        occupied = [plot for plot in self.system.list_plots() if not plot.is_vacant()]
        answers = self.ask("Create charge", [("Allocated plot", "", self.plot_choices(occupied)),
                                             ("Charge year", "2026", None),
                                             ("Payment plan", "One-off payment", list(PLANS))])
        if answers is None:
            return
        charge = self.system.create_charge(get_id(answers[0]), answers[1], PLANS[answers[2]])
        self.show(f"Charge {charge.charge_id} created.\n\n" + charge.get_breakdown_text())

    def create_charges_for_year(self):
        answers = self.ask("Charges for all allocated plots", [
            ("Charge year", "2026", None), ("Payment plan", "One-off payment", list(PLANS))])
        if answers is None:
            return
        created = self.system.create_charges_for_year(answers[0], PLANS[answers[1]])
        if not created:
            self.show("No new charges were needed. Every allocated plot already has a charge for that year.")
        else:
            self.show(f"{len(created)} charge(s) created:\n\n" + make_table(CHARGE_HEADER, created))

    def view_charges(self):
        self.show(make_table(CHARGE_HEADER, self.system.list_charges()))

    def charge_breakdown(self):
        charge_id = self.pick("Charge breakdown", "Charge", self.charge_choices())
        if not charge_id:
            return
        charge = self.system.get_charge(charge_id)
        text = charge.get_breakdown_text()
        if charge.payments:
            text += "\n\nPayments:\n" + make_table(PAYMENT_HEADER, charge.payments)
        self.show(text)

    def change_plan(self):
        charge_id = self.pick("Change payment plan", "Charge", self.charge_choices())
        if not charge_id:
            return
        charge = self.system.get_charge(charge_id)
        current = [label for label, number in PLANS.items() if number == charge.instalments][0]
        answers = self.ask(f"Payment plan for {charge.charge_id}", [("Payment plan", current, list(PLANS))])
        if answers is not None:
            self.system.change_payment_plan(charge.charge_id, PLANS[answers[0]])
            self.show("Payment plan changed.\n\n" + charge.get_breakdown_text())

    def make_payment(self):
        charge_id = self.pick("Make a payment", "Charge to pay", self.charge_choices(unpaid_only=True))
        if not charge_id:
            return
        charge = self.system.get_charge(charge_id)
        if charge.is_paid():
            self.show("This charge is already fully paid.")
            return
        amount_due = charge.get_amount_due_now()
        self.show(charge.get_breakdown_text()
                  + f"\n\nAmount due now: £{amount_due:.2f} ({charge.get_next_payment_text()})")
        answers = self.ask(f"Pay £{amount_due:.2f} for {charge.charge_id}", [
            ("Payment method", "Cash", list(PAYMENT_METHODS)),
            ("Card number (card only, simulation)", "", None),
            ("Payment date (YYYY-MM-DD)", "", None)])
        if answers is None:
            return
        method, card_number, payment_date = answers
        if not self.confirm(f"Take a payment of £{amount_due:.2f} from {charge.holder.name}?"):
            return
        payment = self.system.make_payment(charge.charge_id, amount_due, payment_date,
                                           PAYMENT_METHODS[method], card_number)
        self.show("Payment successful.\n\n" + str(self.system.get_receipt(payment.reference)))

    def holder_account(self):
        holder_id = self.pick("Plot holder account", "Plot holder", self.holder_choices())
        if not holder_id:
            return
        holder = self.system.get_plot_holder(holder_id)
        self.show(f"Account for {holder.name} ({holder.person_id})\n\nCharges:\n"
                  + make_table(CHARGE_HEADER, self.system.list_charges_for_holder(holder_id))
                  + "\n\nPayments:\n"
                  + make_table(PAYMENT_HEADER, self.system.list_payments_for_holder(holder_id))
                  + f"\n\nTotal still owed: £{self.system.get_holder_balance(holder_id):.2f}")

    def print_receipt(self):
        reference = self.pick("Print receipt", "Payment", self.payment_choices())
        if reference:
            self.show(str(self.system.get_receipt(reference)))

    # ------------------------------------------------------------------
    # Reports
    # ------------------------------------------------------------------

    def report_overall(self):
        self.show(self.reports.overall_summary())

    def report_site(self):
        site_id = self.pick("Summary for one site", "Site", self.site_choices())
        if site_id:
            self.show(self.reports.site_summary(site_id))

    def report_plots(self):
        self.show(self.reports.plots_report())

    def report_holders(self):
        self.show(self.reports.plot_holders_report())

    def report_charges(self):
        self.show(self.reports.charges_and_payments_report())

    def report_outstanding(self):
        self.show(self.reports.outstanding_balances_report())

    # ------------------------------------------------------------------
    # Announcements
    # ------------------------------------------------------------------

    def add_announcement(self):
        answers = self.ask("Add announcement", [
            ("Site", "", self.site_choices()), ("Title", "", None), ("Description", "", None),
            ("Publication date (YYYY-MM-DD)", "", None), ("Type", "Maintenance", list(ANNOUNCEMENT_TYPES))])
        if answers is None:
            return
        site, title, description, publication_date, kind = answers
        announcement = self.system.add_announcement(get_id(site), title, description,
                                                    publication_date, ANNOUNCEMENT_TYPES[kind])
        self.show(f"Announcement {announcement.announcement_id} added.\n\n"
                  + make_table(ANNOUNCEMENT_HEADER, self.system.list_announcements()))

    def view_announcements(self):
        self.show(make_table(ANNOUNCEMENT_HEADER, self.system.list_announcements()))

    def read_site_announcements(self):
        site_id = self.pick("Read announcements", "Site", self.site_choices())
        if not site_id:
            return
        site = self.system.get_site(site_id)
        announcements = self.system.list_announcements_for_site(site_id)
        parts = [f"Announcements for {site.name} (newest first)"]
        parts += [LINE + "\n" + announcement.get_full_text() for announcement in announcements]
        if not announcements:
            parts.append("No announcements to show.")
        self.show("\n".join(parts))

    def update_announcement(self):
        announcement_id = self.pick("Update announcement", "Announcement", self.announcement_choices())
        if not announcement_id:
            return
        announcement = self.system.get_announcement(announcement_id)
        answers = self.ask(f"Update {announcement.announcement_id}", [
            ("Title", announcement.title, None), ("Description", announcement.description, None),
            ("Publication date (YYYY-MM-DD)", announcement.publication_date, None),
            ("Type", announcement.announcement_type.value, list(ANNOUNCEMENT_TYPES))])
        if answers is None:
            return
        title, description, publication_date, kind = answers
        self.system.update_announcement(announcement.announcement_id, title, description,
                                        publication_date, ANNOUNCEMENT_TYPES[kind])
        self.show("Announcement updated.\n\n" + announcement.get_full_text())

    def remove_announcement(self):
        announcement_id = self.pick("Remove announcement", "Announcement", self.announcement_choices())
        if announcement_id and self.confirm(f"Remove announcement {announcement_id}?"):
            self.system.remove_announcement(announcement_id)
            self.show("Announcement removed.\n\n"
                      + make_table(ANNOUNCEMENT_HEADER, self.system.list_announcements()))


def start_gui(system):
    root = tk.Tk()
    GreenRootsGUI(root, system)
    root.mainloop()
