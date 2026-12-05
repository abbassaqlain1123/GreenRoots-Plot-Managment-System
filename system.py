"""
system.py
The AllotmentSystem class keeps all the data in memory (dictionaries)
and contains the rules for adding, finding, updating and removing it.

The menu only talks to this class. It never changes the data directly.
"""

from exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from models import (AllotmentSite, Plot, SiteManager, StandardMember,
                    ConcessionaryMember, Allocation)
from validation import clean_id


class AllotmentSystem:

    def __init__(self):
        # Dictionaries give fast look-up by ID, e.g. self.sites["S001"]
        self.sites = {}
        self.plots = {}
        self.plot_holders = {}
        self.allocations = {}
        # Counters used to make IDs like S001, P001, H001, M001, A001
        self.counters = {"S": 0, "P": 0, "H": 0, "M": 0, "A": 0}

    def _make_id(self, prefix):
        """Make the next ID. The counter only goes up after the object is saved,
        so a failed attempt does not waste a number."""
        return f"{prefix}{self.counters[prefix] + 1:03d}"

    # ==============================================================
    # Sites
    # ==============================================================

    def add_site(self, name, location, description, manager_name, manager_phone, manager_email):
        manager = SiteManager(self._make_id("M"), manager_name, manager_phone, manager_email)
        site = AllotmentSite(self._make_id("S"), name, location, description, manager)
        self.counters["M"] += 1
        self.counters["S"] += 1
        self.sites[site.site_id] = site
        return site

    def get_site(self, site_id):
        site_id = clean_id(site_id)
        if site_id not in self.sites:
            raise NotFoundError(f"No site found with ID '{site_id}'.")
        return self.sites[site_id]

    def list_sites(self):
        return list(self.sites.values())

    def update_site(self, site_id, name="", location="", description=""):
        """Empty values mean 'keep the current value'."""
        site = self.get_site(site_id)
        if name:
            site.name = name
        if location:
            site.location = location
        if description:
            site.description = description.strip()
        return site

    def change_site_manager(self, site_id, name, phone, email):
        site = self.get_site(site_id)
        site.manager = SiteManager(self._make_id("M"), name, phone, email)
        self.counters["M"] += 1
        return site.manager

    def remove_site(self, site_id):
        """Removing a site also removes its plots, because plots belong to a site."""
        site = self.get_site(site_id)
        if site.count_occupied_plots() > 0:
            raise OperationNotAllowedError(
                "This site still has occupied plots. Remove those allocations first.")
        for plot_id in list(site.plots):
            del self.plots[plot_id]
        del self.sites[site.site_id]

    def add_facility(self, site_id, facility):
        self.get_site(site_id).add_facility(facility)

    def remove_facility(self, site_id, facility):
        self.get_site(site_id).remove_facility(facility)

    # ==============================================================
    # Plots
    # ==============================================================

    def add_plot(self, site_id, size, location):
        site = self.get_site(site_id)
        plot = Plot(self._make_id("P"), site.site_id, size, location)
        self.counters["P"] += 1
        self.plots[plot.plot_id] = plot
        site.add_plot(plot)
        return plot

    def get_plot(self, plot_id):
        plot_id = clean_id(plot_id)
        if plot_id not in self.plots:
            raise NotFoundError(f"No plot found with ID '{plot_id}'.")
        return self.plots[plot_id]

    def list_plots(self):
        return list(self.plots.values())

    def list_plots_for_site(self, site_id):
        return list(self.get_site(site_id).plots.values())

    def update_plot(self, plot_id, size="", location=""):
        plot = self.get_plot(plot_id)
        if size:
            plot.size = size
        if location:
            plot.location = location
        return plot

    def remove_plot(self, plot_id):
        plot = self.get_plot(plot_id)
        if not plot.is_vacant():
            raise OperationNotAllowedError(
                "This plot is occupied. Remove the allocation before removing the plot.")
        self.sites[plot.site_id].remove_plot(plot.plot_id)
        del self.plots[plot.plot_id]

    # ==============================================================
    # Plot holders
    # ==============================================================

    def _email_in_use(self, email, ignore_id=None):
        """True if another plot holder already uses this email."""
        for holder in self.plot_holders.values():
            if holder.email.lower() == email.strip().lower() and holder.person_id != ignore_id:
                return True
        return False

    def add_plot_holder(self, member_type, name, phone, email, address, concession_type=""):
        if self._email_in_use(email):
            raise ValidationError("A plot holder with this email already exists.")

        holder_id = self._make_id("H")
        member_type = member_type.strip().lower()
        if member_type == "standard":
            holder = StandardMember(holder_id, name, phone, email, address)
        elif member_type == "concessionary":
            holder = ConcessionaryMember(holder_id, name, phone, email, address, concession_type)
        else:
            raise ValidationError("Member type must be 'standard' or 'concessionary'.")

        self.counters["H"] += 1
        self.plot_holders[holder_id] = holder
        return holder

    def get_plot_holder(self, holder_id):
        holder_id = clean_id(holder_id)
        if holder_id not in self.plot_holders:
            raise NotFoundError(f"No plot holder found with ID '{holder_id}'.")
        return self.plot_holders[holder_id]

    def list_plot_holders(self):
        return list(self.plot_holders.values())

    def search_plot_holders(self, text):
        """Find plot holders whose name contains the text (not case sensitive)."""
        text = text.strip().lower()
        return [holder for holder in self.plot_holders.values() if text in holder.name.lower()]

    def update_plot_holder(self, holder_id, name="", phone="", email="", address=""):
        holder = self.get_plot_holder(holder_id)
        if email and self._email_in_use(email, ignore_id=holder.person_id):
            raise ValidationError("Another plot holder already uses this email.")
        if name:
            holder.name = name
        if phone:
            holder.phone = phone
        if email:
            holder.email = email
        if address:
            holder.address = address
        return holder

    def remove_plot_holder(self, holder_id):
        holder = self.get_plot_holder(holder_id)
        if holder.plot_ids:
            raise OperationNotAllowedError(
                f"{holder.name} still has plot(s) {', '.join(holder.plot_ids)}. "
                "Remove those allocations first.")
        del self.plot_holders[holder.person_id]

    # ==============================================================
    # Allocations (Day 2)
    # ==============================================================

    def list_vacant_plots(self):
        return [plot for plot in self.plots.values() if plot.is_vacant()]

    def allocate_plot(self, holder_id, plot_id, allocation_date):
        """Give a vacant plot to a plot holder.
        Every rule is checked BEFORE anything is changed, so a failed
        allocation never leaves the data half-updated."""
        holder = self.get_plot_holder(holder_id)
        plot = self.get_plot(plot_id)

        if not plot.is_vacant():
            raise OperationNotAllowedError(
                f"Plot {plot.plot_id} is already occupied by {plot.holder_id}.")
        if not holder.can_take_another_plot():
            raise OperationNotAllowedError(
                f"{holder.name} already has the maximum of {holder.MAX_PLOTS} plots.")
        allocation = Allocation(self._make_id("A"), holder, plot, allocation_date)  # checks the date

        # All checks passed: update both sides of the relationship
        plot.occupy(holder.person_id)
        holder.add_plot(plot.plot_id)
        self.counters["A"] += 1
        self.allocations[allocation.allocation_id] = allocation
        return allocation

    def get_allocation(self, allocation_id):
        allocation_id = clean_id(allocation_id)
        if allocation_id not in self.allocations:
            raise NotFoundError(f"No allocation found with ID '{allocation_id}'.")
        return self.allocations[allocation_id]

    def list_allocations(self):
        return list(self.allocations.values())

    def list_allocations_for_holder(self, holder_id):
        holder = self.get_plot_holder(holder_id)
        return [allocation for allocation in self.allocations.values()
                if allocation.holder is holder]

    def change_allocation(self, allocation_id, new_plot_id="", new_date=""):
        """Move an allocation to another plot and/or change its date.
        Empty values mean 'keep the current value'."""
        allocation = self.get_allocation(allocation_id)

        # 1. Check the new plot first (nothing is changed yet)
        new_plot = None
        if new_plot_id:
            new_plot = self.get_plot(new_plot_id)
            if new_plot is allocation.plot:
                raise OperationNotAllowedError("This allocation is already for that plot.")
            if not new_plot.is_vacant():
                raise OperationNotAllowedError(
                    f"Plot {new_plot.plot_id} is already occupied by {new_plot.holder_id}.")

        # 2. Change the date (the setter checks it)
        if new_date:
            allocation.allocation_date = new_date

        # 3. Move to the new plot and keep both sides linked
        if new_plot:
            old_plot = allocation.plot
            old_plot.release()
            allocation.holder.remove_plot(old_plot.plot_id)
            new_plot.occupy(allocation.holder.person_id)
            allocation.holder.add_plot(new_plot.plot_id)
            allocation.plot = new_plot
        return allocation

    def remove_allocation(self, allocation_id):
        """End an allocation: the plot becomes vacant again."""
        allocation = self.get_allocation(allocation_id)
        allocation.plot.release()
        allocation.holder.remove_plot(allocation.plot.plot_id)
        del self.allocations[allocation.allocation_id]
