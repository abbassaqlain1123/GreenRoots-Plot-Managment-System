"""
menu.py
A simple text menu for the GreenRoots Allotment System.

The menu only asks questions and prints results. All the rules
are inside AllotmentSystem (system.py).
"""

from billing import MaintenanceCharge, PaymentMethod
from exceptions import GreenRootsError, ValidationError
from models import ConcessionaryMember, AnnouncementType
from reports import ReportGenerator


def ask(prompt):
    return input(prompt).strip()


def confirm(prompt):
    return ask(prompt + " (y/n): ").lower() == "y"


def pause():
    """Wait so the user can read the result before the menu is shown again."""
    input("\nPress Enter to continue...")


def print_line():
    print("-" * 70)


class Menu:

    def __init__(self, system):
        self.system = system
        self.reports = ReportGenerator(system)

    # ------------------------------------------------------------------
    # Main menu and a reusable sub-menu
    # ------------------------------------------------------------------

    def run(self):
        while True:
            print()
            print("=" * 40)
            print("     GreenRoots Allotment System")
            print("=" * 40)
            print("1. Manage sites")
            print("2. Manage plots")
            print("3. Manage plot holders")
            print("4. Manage allocations")
            print("5. Charges and payments")
            print("6. Reports (site manager)")
            print("7. Announcements")
            print("0. Exit")
            choice = ask("Choose an option: ")

            if choice == "1":
                self.sites_menu()
            elif choice == "2":
                self.plots_menu()
            elif choice == "3":
                self.plot_holders_menu()
            elif choice == "4":
                self.allocations_menu()
            elif choice == "5":
                self.charges_menu()
            elif choice == "6":
                self.reports_menu()
            elif choice == "7":
                self.announcements_menu()
            elif choice == "0":
                print("Goodbye!")
                break
            else:
                print("Invalid option, please try again.")

    def show_sub_menu(self, title, options):
        """options is a dictionary like {"1": ("Add site", self.add_site)}"""
        while True:
            print(f"\n--- {title} ---")
            for key, (label, _) in options.items():
                print(f"{key}. {label}")
            print("0. Back")
            choice = ask("Choose an option: ")

            if choice == "0":
                return
            if choice in options:
                label, action = options[choice]
                try:
                    action()
                except GreenRootsError as error:
                    print(f"\nError: {error}")
                pause()
            else:
                print("Invalid option, please try again.")

    # ------------------------------------------------------------------
    # Sites
    # ------------------------------------------------------------------

    def sites_menu(self):
        self.show_sub_menu("Manage Sites", {
            "1": ("Add site", self.add_site),
            "2": ("View all sites", self.view_sites),
            "3": ("View site details", self.view_site_details),
            "4": ("Update site", self.update_site),
            "5": ("Remove site", self.remove_site),
            "6": ("Add shared facility", self.add_facility),
            "7": ("Remove shared facility", self.remove_facility),
        })

    def add_site(self):
        print("\nEnter the new site details.")
        name = ask("Site name: ")
        location = ask("Location: ")
        description = ask("Description (optional): ")
        print("Site manager details:")
        manager_name = ask("  Manager name: ")
        manager_phone = ask("  Manager phone: ")
        manager_email = ask("  Manager email: ")
        site = self.system.add_site(name, location, description,
                                    manager_name, manager_phone, manager_email)
        print(f"Site added with ID {site.site_id}.")

    def view_sites(self):
        sites = self.system.list_sites()
        if not sites:
            print("\nThere are no sites yet.")
            return
        print(f"\n{'ID':<6} {'Name':<24} {'Location':<18} {'Plots':>5}")
        print_line()
        for site in sites:
            print(site)

    def view_site_details(self):
        site = self.system.get_site(ask("Site ID: "))
        print_line()
        print(f"Site ID:     {site.site_id}")
        print(f"Name:        {site.name}")
        print(f"Location:    {site.location}")
        print(f"Description: {site.description or '-'}")
        print(f"Manager:     {site.manager}")
        print(f"Facilities:  {', '.join(sorted(site.facilities)) or '-'}")
        print(f"Plots:       {site.count_plots()} total, "
              f"{site.count_occupied_plots()} occupied, {site.count_vacant_plots()} vacant")
        print_line()
        self.print_plots(list(site.plots.values()))

    def update_site(self):
        site = self.system.get_site(ask("Site ID: "))
        print("Press Enter to keep the current value.")
        name = ask(f"Name [{site.name}]: ")
        location = ask(f"Location [{site.location}]: ")
        description = ask(f"Description [{site.description}]: ")
        self.system.update_site(site.site_id, name, location, description)

        if confirm("Change the site manager?"):
            manager_name = ask("  New manager name: ")
            manager_phone = ask("  New manager phone: ")
            manager_email = ask("  New manager email: ")
            self.system.change_site_manager(site.site_id, manager_name, manager_phone, manager_email)
        print("Site updated.")

    def remove_site(self):
        site = self.system.get_site(ask("Site ID: "))
        if confirm(f"Remove '{site.name}' and its {site.count_plots()} plot(s)?"):
            self.system.remove_site(site.site_id)
            print("Site removed.")
        else:
            print("Cancelled.")

    def add_facility(self):
        site = self.system.get_site(ask("Site ID: "))
        facility = ask("Facility name (e.g. Tool shed): ")
        self.system.add_facility(site.site_id, facility)
        print(f"Facility added to {site.name}.")

    def remove_facility(self):
        site = self.system.get_site(ask("Site ID: "))
        print(f"Current facilities: {', '.join(sorted(site.facilities)) or '-'}")
        facility = ask("Facility to remove: ")
        self.system.remove_facility(site.site_id, facility)
        print("Facility removed.")

    # ------------------------------------------------------------------
    # Plots
    # ------------------------------------------------------------------

    def plots_menu(self):
        self.show_sub_menu("Manage Plots", {
            "1": ("Add plot", self.add_plot),
            "2": ("View all plots", self.view_all_plots),
            "3": ("View plots in a site", self.view_site_plots),
            "4": ("Update plot", self.update_plot),
            "5": ("Remove plot", self.remove_plot),
        })

    def print_plots(self, plots):
        if not plots:
            print("No plots to show.")
            return
        print(f"\n{'ID':<6} {'Site':<6} {'Size (m2)':>9}  {'Location':<18} {'Status':<9} Holder")
        print_line()
        for plot in plots:
            print(plot)

    def add_plot(self):
        site = self.system.get_site(ask("Site ID for the new plot: "))
        size = ask("Plot size in square metres: ")
        location = ask("Location inside the site (e.g. Row A, No. 3): ")
        plot = self.system.add_plot(site.site_id, size, location)
        print(f"Plot {plot.plot_id} added to {site.name}.")

    def view_all_plots(self):
        self.print_plots(self.system.list_plots())

    def view_site_plots(self):
        self.print_plots(self.system.list_plots_for_site(ask("Site ID: ")))

    def update_plot(self):
        plot = self.system.get_plot(ask("Plot ID: "))
        print("Press Enter to keep the current value.")
        size = ask(f"Size in m2 [{plot.size}]: ")
        location = ask(f"Location [{plot.location}]: ")
        self.system.update_plot(plot.plot_id, size, location)
        print("Plot updated.")

    def remove_plot(self):
        plot = self.system.get_plot(ask("Plot ID: "))
        if confirm(f"Remove plot {plot.plot_id} ({plot.location})?"):
            self.system.remove_plot(plot.plot_id)
            print("Plot removed.")
        else:
            print("Cancelled.")

    # ------------------------------------------------------------------
    # Plot holders
    # ------------------------------------------------------------------

    def plot_holders_menu(self):
        self.show_sub_menu("Manage Plot Holders", {
            "1": ("Add plot holder", self.add_plot_holder),
            "2": ("View all plot holders", self.view_plot_holders),
            "3": ("Search by name", self.search_plot_holders),
            "4": ("Update plot holder", self.update_plot_holder),
            "5": ("Remove plot holder", self.remove_plot_holder),
        })

    def print_plot_holders(self, holders):
        if not holders:
            print("No plot holders to show.")
            return
        print(f"\n{'ID':<6} {'Name':<20} {'Type':<14} {'Phone':<15} Email")
        print_line()
        for holder in holders:
            print(holder)

    def add_plot_holder(self):
        print("\nMember type: 1. Standard   2. Concessionary")
        choice = ask("Choose type: ")
        if choice == "1":
            member_type = "standard"
        elif choice == "2":
            member_type = "concessionary"
        else:
            print("Invalid member type.")
            return

        name = ask("Full name: ")
        phone = ask("Phone: ")
        email = ask("Email: ")
        address = ask("Address: ")
        concession_type = ""
        if member_type == "concessionary":
            print("Concession types: " + ", ".join(ConcessionaryMember.CONCESSION_TYPES))
            concession_type = ask("Concession type: ")

        holder = self.system.add_plot_holder(member_type, name, phone, email,
                                             address, concession_type)
        print(f"Plot holder added with ID {holder.person_id}.")

    def view_plot_holders(self):
        self.print_plot_holders(self.system.list_plot_holders())

    def search_plot_holders(self):
        self.print_plot_holders(self.system.search_plot_holders(ask("Name to search for: ")))

    def update_plot_holder(self):
        holder = self.system.get_plot_holder(ask("Plot holder ID: "))
        print("Press Enter to keep the current value.")
        name = ask(f"Name [{holder.name}]: ")
        phone = ask(f"Phone [{holder.phone}]: ")
        email = ask(f"Email [{holder.email}]: ")
        address = ask(f"Address [{holder.address}]: ")
        self.system.update_plot_holder(holder.person_id, name, phone, email, address)
        print("Plot holder updated.")

    def remove_plot_holder(self):
        holder = self.system.get_plot_holder(ask("Plot holder ID: "))
        if confirm(f"Remove {holder.name}?"):
            self.system.remove_plot_holder(holder.person_id)
            print("Plot holder removed.")
        else:
            print("Cancelled.")

    # ------------------------------------------------------------------
    # Allocations (Day 2)
    # ------------------------------------------------------------------

    def allocations_menu(self):
        self.show_sub_menu("Manage Allocations", {
            "1": ("Allocate a plot", self.allocate_plot),
            "2": ("View all allocations", self.view_allocations),
            "3": ("View vacant plots", self.view_vacant_plots),
            "4": ("View a plot holder's plots", self.view_holder_allocations),
            "5": ("Change an allocation", self.change_allocation),
            "6": ("Remove an allocation", self.remove_allocation),
        })

    def print_allocations(self, allocations):
        if not allocations:
            print("No allocations to show.")
            return
        print(f"\n{'ID':<6} {'Holder':<7} {'Name':<20} {'Plot':<6} {'Site':<6} Date")
        print_line()
        for allocation in allocations:
            print(allocation)

    def allocate_plot(self):
        if not self.system.list_vacant_plots():
            print("\nThere are no vacant plots at the moment.")
            return
        self.view_vacant_plots()
        holder = self.system.get_plot_holder(ask("\nPlot holder ID: "))
        plot_id = ask("Plot ID: ")
        allocation_date = ask("Allocation date (YYYY-MM-DD): ")
        allocation = self.system.allocate_plot(holder.person_id, plot_id, allocation_date)
        print(f"Plot {allocation.plot.plot_id} allocated to {holder.name} "
              f"(allocation {allocation.allocation_id}).")

    def view_allocations(self):
        self.print_allocations(self.system.list_allocations())

    def view_vacant_plots(self):
        print("\nVacant plots:")
        self.print_plots(self.system.list_vacant_plots())

    def view_holder_allocations(self):
        holder = self.system.get_plot_holder(ask("Plot holder ID: "))
        print(f"\n{holder.name} has {len(holder.plot_ids)} of {holder.MAX_PLOTS} allowed plots.")
        self.print_allocations(self.system.list_allocations_for_holder(holder.person_id))

    def change_allocation(self):
        allocation = self.system.get_allocation(ask("Allocation ID: "))
        print(f"Current plot: {allocation.plot.plot_id}   Current date: {allocation.allocation_date}")
        print("Press Enter to keep the current value.")
        new_plot_id = ask("Move to plot ID: ")
        new_date = ask(f"Allocation date [{allocation.allocation_date}]: ")
        self.system.change_allocation(allocation.allocation_id, new_plot_id, new_date)
        print("Allocation updated.")

    def remove_allocation(self):
        allocation = self.system.get_allocation(ask("Allocation ID: "))
        if confirm(f"End {allocation.holder.name}'s allocation of plot {allocation.plot.plot_id}?"):
            self.system.remove_allocation(allocation.allocation_id)
            print("Allocation removed. The plot is now vacant.")
        else:
            print("Cancelled.")

    # ------------------------------------------------------------------
    # Charges and payments (Day 3)
    # ------------------------------------------------------------------

    def charges_menu(self):
        self.show_sub_menu("Charges and Payments", {
            "1": ("View charging rules", self.view_charging_rules),
            "2": ("Create a charge for one plot", self.create_charge),
            "3": ("Create charges for all allocated plots", self.create_charges_for_year),
            "4": ("View all charges", self.view_charges),
            "5": ("View charge breakdown", self.view_charge_breakdown),
            "6": ("Change payment plan", self.change_payment_plan),
            "7": ("Make a payment", self.make_payment),
            "8": ("View a plot holder's charges and payments", self.view_holder_account),
            "9": ("Print a receipt", self.print_receipt),
        })

    def print_charges(self, charges):
        if not charges:
            print("No charges to show.")
            return
        print(f"\n{'ID':<6} {'Year':<5} {'Holder':<6} {'Name':<18} {'Plot':<6} "
              f"{'Total':>8}  {'Paid':>8}  {'Owed':>8}  Status")
        print_line()
        for charge in charges:
            print(charge)

    def print_payments(self, payments):
        if not payments:
            print("No payments to show.")
            return
        print(f"\n{'Ref':<8} {'Date':<11} {'Holder':<6} {'Charge':<6} {'Type':<18} "
              f"{'Method':<17} {'Amount':>9}")
        print_line()
        for payment in payments:
            print(payment)

    def ask_instalments(self):
        print("Payment plan: 1 = one-off payment, 2 to 4 = number of instalments")
        return ask("Plan (1-4): ")

    def view_charging_rules(self):
        print(f"""
Yearly maintenance charge for each plot:
  Plot rent        = plot size (m2) x £{MaintenanceCharge.RATE_PER_SQ_METRE:.2f}
  Concession       = {ConcessionaryMember.DISCOUNT_RATE:.0%} off the plot rent for concessionary members
  Facilities levy  = £{MaintenanceCharge.LEVY_PER_FACILITY:.2f} for each shared facility at the site
  Total            = plot rent - concession + facilities levy
Payment plans: one-off, or 2 to {MaintenanceCharge.MAX_INSTALMENTS} instalments.""")

    def create_charge(self):
        plot = self.system.get_plot(ask("Plot ID: "))
        year = ask("Charge year (e.g. 2026): ")
        instalments = self.ask_instalments()
        charge = self.system.create_charge(plot.plot_id, year, instalments)
        print(f"\nCharge {charge.charge_id} created.\n")
        print(charge.get_breakdown_text())

    def create_charges_for_year(self):
        year = ask("Charge year (e.g. 2026): ")
        instalments = self.ask_instalments()
        created = self.system.create_charges_for_year(year, instalments)
        if not created:
            print("No new charges were needed. Every allocated plot already has a charge for that year.")
            return
        print(f"\n{len(created)} charge(s) created:")
        self.print_charges(created)

    def view_charges(self):
        self.print_charges(self.system.list_charges())

    def view_charge_breakdown(self):
        charge = self.system.get_charge(ask("Charge ID: "))
        print()
        print(charge.get_breakdown_text())
        if charge.payments:
            self.print_payments(charge.payments)

    def change_payment_plan(self):
        charge = self.system.get_charge(ask("Charge ID: "))
        print(f"Current plan: {charge.get_plan_text()}")
        self.system.change_payment_plan(charge.charge_id, self.ask_instalments())
        print(f"Plan changed to: {charge.get_plan_text()}")

    def choose_payment_method(self):
        print("Payment method: 1. Cash   2. Card   3. Bank transfer")
        methods = {"1": PaymentMethod.CASH, "2": PaymentMethod.CARD, "3": PaymentMethod.BANK_TRANSFER}
        choice = ask("Choose method: ")
        if choice not in methods:
            raise ValidationError("Invalid payment method.")
        return methods[choice]

    def make_payment(self):
        charge = self.system.get_charge(ask("Charge ID: "))
        if charge.is_paid():
            print("This charge is already fully paid.")
            return
        print()
        print(charge.get_breakdown_text())
        amount_due = charge.get_amount_due_now()
        print(f"\nAmount due now: £{amount_due:.2f} ({charge.get_next_payment_text()})")

        method = self.choose_payment_method()
        card_number = ""
        if method == PaymentMethod.CARD:
            card_number = ask("Card number (16 digits - this is only a simulation): ")
        payment_date = ask("Payment date (YYYY-MM-DD): ")
        if not confirm(f"Take a payment of £{amount_due:.2f}?"):
            print("Cancelled. No payment was taken.")
            return

        payment = self.system.make_payment(charge.charge_id, amount_due, payment_date,
                                           method, card_number)
        print("\nPayment successful.\n")
        print(self.system.get_receipt(payment.reference))

    def view_holder_account(self):
        holder = self.system.get_plot_holder(ask("Plot holder ID: "))
        print(f"\nAccount for {holder.name} ({holder.person_id})")
        print("Charges:")
        self.print_charges(self.system.list_charges_for_holder(holder.person_id))
        print("\nPayments:")
        self.print_payments(self.system.list_payments_for_holder(holder.person_id))
        print(f"\nTotal still owed: £{self.system.get_holder_balance(holder.person_id):.2f}")

    def print_receipt(self):
        receipt = self.system.get_receipt(ask("Transaction reference (e.g. TXN0001): "))
        print()
        print(receipt)

    # ------------------------------------------------------------------
    # Reports (Day 4)
    # ------------------------------------------------------------------

    def reports_menu(self):
        self.show_sub_menu("Reports (site manager)", {
            "1": ("Overall summary", self.report_overall),
            "2": ("Summary for one site", self.report_site),
            "3": ("Occupied and vacant plots", self.report_plots),
            "4": ("Plot holders and their allocations", self.report_plot_holders),
            "5": ("Charges and payment history", self.report_charges),
            "6": ("Outstanding balances", self.report_outstanding),
        })

    def report_overall(self):
        print("\n" + self.reports.overall_summary())

    def report_site(self):
        site_id = ask("Site ID: ")
        print("\n" + self.reports.site_summary(site_id))

    def report_plots(self):
        print("\n" + self.reports.plots_report())

    def report_plot_holders(self):
        print("\n" + self.reports.plot_holders_report())

    def report_charges(self):
        print("\n" + self.reports.charges_and_payments_report())

    def report_outstanding(self):
        print("\n" + self.reports.outstanding_balances_report())

    # ------------------------------------------------------------------
    # Announcements (Day 4)
    # ------------------------------------------------------------------

    def announcements_menu(self):
        self.show_sub_menu("Announcements", {
            "1": ("Add announcement", self.add_announcement),
            "2": ("View all announcements", self.view_announcements),
            "3": ("Read announcements for a site", self.read_site_announcements),
            "4": ("Update announcement", self.update_announcement),
            "5": ("Remove announcement", self.remove_announcement),
        })

    def print_announcements(self, announcements):
        if not announcements:
            print("No announcements to show.")
            return
        print(f"\n{'ID':<6} {'Site':<6} {'Date':<11} {'Type':<17} Title")
        print_line()
        for announcement in announcements:
            print(announcement)

    def choose_announcement_type(self, allow_blank=False):
        print("Type: 1. Maintenance   2. Event   3. Facility closure   4. Other")
        types = {"1": AnnouncementType.MAINTENANCE, "2": AnnouncementType.EVENT,
                 "3": AnnouncementType.FACILITY_CLOSURE, "4": AnnouncementType.OTHER}
        choice = ask("Choose type: ")
        if allow_blank and choice == "":
            return None
        if choice not in types:
            raise ValidationError("Invalid announcement type.")
        return types[choice]

    def add_announcement(self):
        site = self.system.get_site(ask("Site ID: "))
        title = ask("Title: ")
        description = ask("Description: ")
        publication_date = ask("Publication date (YYYY-MM-DD): ")
        announcement_type = self.choose_announcement_type()
        announcement = self.system.add_announcement(site.site_id, title, description,
                                                    publication_date, announcement_type)
        print(f"Announcement {announcement.announcement_id} added to {site.name}.")

    def view_announcements(self):
        self.print_announcements(self.system.list_announcements())

    def read_site_announcements(self):
        site = self.system.get_site(ask("Site ID: "))
        announcements = self.system.list_announcements_for_site(site.site_id)
        print(f"\nAnnouncements for {site.name} (newest first)")
        if not announcements:
            print("No announcements to show.")
        for announcement in announcements:
            print_line()
            print(announcement.get_full_text())

    def update_announcement(self):
        announcement = self.system.get_announcement(ask("Announcement ID: "))
        print("Press Enter to keep the current value.")
        title = ask(f"Title [{announcement.title}]: ")
        description = ask(f"Description [{announcement.description}]: ")
        publication_date = ask(f"Publication date [{announcement.publication_date}]: ")
        print(f"Current type: {announcement.announcement_type.value}")
        announcement_type = self.choose_announcement_type(allow_blank=True)
        self.system.update_announcement(announcement.announcement_id, title, description,
                                        publication_date, announcement_type)
        print("Announcement updated.")

    def remove_announcement(self):
        announcement = self.system.get_announcement(ask("Announcement ID: "))
        if confirm(f"Remove '{announcement.title}'?"):
            self.system.remove_announcement(announcement.announcement_id)
            print("Announcement removed.")
        else:
            print("Cancelled.")
