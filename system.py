"""
system.py
The AllotmentSystem class keeps all the data in memory (dictionaries)
and contains the rules for adding, finding, updating and removing it.

The menu only talks to this class. It never changes the data directly.
"""

from billing import (MaintenanceCharge, OneOffPayment, InstalmentPayment,
                     PaymentMethod, PaymentProcessor, Receipt)
from exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from models import (AllotmentSite, Plot, SiteManager, StandardMember,
                    ConcessionaryMember, Allocation, Announcement)
from validation import clean_id, check_year, check_date, check_positive_number


class AllotmentSystem:

    def __init__(self):
        # Dictionaries give fast look-up by ID, e.g. self.sites["S001"]
        self.sites = {}
        self.plots = {}
        self.plot_holders = {}
        self.allocations = {}
        self.charges = {}
        self.payments = {}          # transaction reference -> Payment
        self.processor = PaymentProcessor()
        self.announcements = {}
        # Counters used to make IDs like S001, P001, H001, M001, A001, C001, N001, TXN0001
        self.counters = {"S": 0, "P": 0, "H": 0, "M": 0, "A": 0, "C": 0, "N": 0, "T": 0}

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
        """Removing a site also removes its plots and announcements, because they belong to it."""
        site = self.get_site(site_id)
        if site.count_occupied_plots() > 0:
            raise OperationNotAllowedError(
                "This site still has occupied plots. Remove those allocations first.")
        for plot_id in list(site.plots):
            del self.plots[plot_id]
        for announcement in self.list_announcements_for_site(site.site_id):
            del self.announcements[announcement.announcement_id]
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
        balance = self.get_holder_balance(holder.person_id)
        if balance > 0:
            raise OperationNotAllowedError(
                f"{holder.name} still owes £{balance:.2f}. It must be paid first.")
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

    # ==============================================================
    # Maintenance charges (Day 3)
    # ==============================================================

    def _has_charge(self, plot_id, year):
        for charge in self.charges.values():
            if charge.plot_id == plot_id and charge.year == year:
                return True
        return False

    def create_charge(self, plot_id, year, instalments=1):
        """Create the yearly charge for an allocated plot.
        Rule: one charge per plot per year."""
        plot = self.get_plot(plot_id)
        year = check_year(year)
        if plot.is_vacant():
            raise OperationNotAllowedError(
                f"Plot {plot.plot_id} is vacant. Only allocated plots can be charged.")
        if self._has_charge(plot.plot_id, year):
            raise OperationNotAllowedError(f"Plot {plot.plot_id} already has a charge for {year}.")

        holder = self.plot_holders[plot.holder_id]
        site = self.sites[plot.site_id]
        charge = MaintenanceCharge(self._make_id("C"), year, plot, holder,
                                   len(site.facilities), instalments)
        self.counters["C"] += 1
        self.charges[charge.charge_id] = charge
        return charge

    def create_charges_for_year(self, year, instalments=1):
        """Create a charge for every allocated plot that has no charge for this year yet."""
        year = check_year(year)
        created = []
        for plot in self.plots.values():
            if not plot.is_vacant() and not self._has_charge(plot.plot_id, year):
                created.append(self.create_charge(plot.plot_id, year, instalments))
        return created

    def get_charge(self, charge_id):
        charge_id = clean_id(charge_id)
        if charge_id not in self.charges:
            raise NotFoundError(f"No charge found with ID '{charge_id}'.")
        return self.charges[charge_id]

    def list_charges(self):
        return list(self.charges.values())

    def list_charges_for_holder(self, holder_id):
        holder = self.get_plot_holder(holder_id)
        return [charge for charge in self.charges.values() if charge.holder is holder]

    def list_charges_for_site(self, site_id):
        site = self.get_site(site_id)
        return [charge for charge in self.charges.values() if charge.site_id == site.site_id]

    def get_holder_balance(self, holder_id):
        """Total amount the plot holder still owes."""
        return round(sum(charge.get_outstanding()
                         for charge in self.list_charges_for_holder(holder_id)), 2)

    def change_payment_plan(self, charge_id, instalments):
        charge = self.get_charge(charge_id)
        if charge.payments:
            raise OperationNotAllowedError(
                "The payment plan cannot be changed after payments have started.")
        charge.instalments = instalments
        return charge

    # ==============================================================
    # Payments (Day 3)
    # ==============================================================

    def make_payment(self, charge_id, amount, payment_date, method, card_number=""):
        """Take a (simulated) payment towards a charge.
        All checks happen first. Nothing is recorded unless the payment succeeds."""
        charge = self.get_charge(charge_id)
        if charge.is_paid():
            raise OperationNotAllowedError(f"Charge {charge.charge_id} is already fully paid.")

        amount = round(check_positive_number(amount, "Amount"), 2)
        amount_due = charge.get_amount_due_now()
        if amount != amount_due:
            raise ValidationError(
                f"The amount due now ({charge.get_next_payment_text()}) is £{amount_due:.2f}.")
        payment_date = check_date(payment_date, "Payment date")
        if not isinstance(method, PaymentMethod):
            raise ValidationError("Please choose a valid payment method.")

        # Simulated bank step - may raise PaymentFailedError
        card_last4 = self.processor.process(method, amount, card_number)

        reference = f"TXN{self.counters['T'] + 1:04d}"
        if charge.instalments == 1:
            payment = OneOffPayment(reference, charge, amount, payment_date, method, card_last4)
        else:
            payment = InstalmentPayment(reference, charge, amount, payment_date, method, card_last4,
                                        len(charge.payments) + 1, charge.instalments)
        charge.add_payment(payment)
        self.counters["T"] += 1
        self.payments[reference] = payment
        return payment

    def get_payment(self, reference):
        reference = clean_id(reference)
        if reference not in self.payments:
            raise NotFoundError(f"No payment found with reference '{reference}'.")
        return self.payments[reference]

    def list_payments(self):
        return list(self.payments.values())

    def list_payments_for_holder(self, holder_id):
        holder = self.get_plot_holder(holder_id)
        return [payment for payment in self.payments.values() if payment.charge.holder is holder]

    def get_receipt(self, reference):
        return Receipt(self.get_payment(reference))

    # ==============================================================
    # Announcements (Day 4)
    # ==============================================================

    def add_announcement(self, site_id, title, description, publication_date, announcement_type):
        site = self.get_site(site_id)
        announcement = Announcement(self._make_id("N"), site.site_id, title, description,
                                    publication_date, announcement_type)
        self.counters["N"] += 1
        self.announcements[announcement.announcement_id] = announcement
        return announcement

    def get_announcement(self, announcement_id):
        announcement_id = clean_id(announcement_id)
        if announcement_id not in self.announcements:
            raise NotFoundError(f"No announcement found with ID '{announcement_id}'.")
        return self.announcements[announcement_id]

    def list_announcements(self):
        """Newest first. YYYY-MM-DD text dates sort in the right order."""
        return sorted(self.announcements.values(),
                      key=lambda announcement: announcement.publication_date, reverse=True)

    def list_announcements_for_site(self, site_id):
        site = self.get_site(site_id)
        return [announcement for announcement in self.list_announcements()
                if announcement.site_id == site.site_id]

    def update_announcement(self, announcement_id, title="", description="",
                            publication_date="", announcement_type=None):
        """Empty values mean 'keep the current value'."""
        announcement = self.get_announcement(announcement_id)
        if title:
            announcement.title = title
        if description:
            announcement.description = description
        if publication_date:
            announcement.publication_date = publication_date
        if announcement_type is not None:
            announcement.announcement_type = announcement_type
        return announcement

    def remove_announcement(self, announcement_id):
        announcement = self.get_announcement(announcement_id)
        del self.announcements[announcement.announcement_id]
