"""
menu.py
A simple text menu for the GreenRoots Allotment System.

The menu only asks questions and prints results. All the rules
are inside AllotmentSystem (system.py).
"""

from exceptions import GreenRootsError
from models import ConcessionaryMember


def ask(prompt):
    return input(prompt).strip()


def confirm(prompt):
    return ask(prompt + " (y/n): ").lower() == "y"


def print_line():
    print("-" * 70)


class Menu:

    def __init__(self, system):
        self.system = system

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
