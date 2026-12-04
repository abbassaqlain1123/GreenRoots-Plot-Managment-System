"""
system.py
The AllotmentSystem class keeps all the data in memory (dictionaries)
and contains the rules for adding, finding, updating and removing it.

The menu only talks to this class. It never changes the data directly.
"""

from exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from models import AllotmentSite, Plot, SiteManager, StandardMember, ConcessionaryMember
from validation import clean_id


class AllotmentSystem:

    def __init__(self):
        # Dictionaries give fast look-up by ID, e.g. self.sites["S001"]
        self.sites = {}
        self.plots = {}
        self.plot_holders = {}
        # Counters used to make IDs like S001, P001, H001, M001
        self.counters = {"S": 0, "P": 0, "H": 0, "M": 0}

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
        del self.plot_holders[holder.person_id]
