"""
models.py
The main classes (objects) of the GreenRoots Allotment System.

Day 1: Person, SiteManager, PlotHolder (Standard / Concessionary),
       Plot and AllotmentSite.
Day 2: Allocation, and links between plots and plot holders.
Day 4: Announcement (site notices).
"""

from enum import Enum

from exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from validation import check_text, check_phone, check_email, check_positive_number, check_date


class PlotStatus(Enum):
    """The two states a plot can be in."""
    VACANT = "Vacant"
    OCCUPIED = "Occupied"


# ------------------------------------------------------------------
# People
# ------------------------------------------------------------------

class Person:
    """Base class for every person in the system.

    The data is kept in 'private' attributes (starting with _) and is
    changed through properties, so every new value is checked first.
    """

    def __init__(self, person_id, name, phone, email):
        self.person_id = person_id
        self.name = name          # these three lines use the setters below
        self.phone = phone
        self.email = email

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = check_text(value, "Name")

    @property
    def phone(self):
        return self._phone

    @phone.setter
    def phone(self, value):
        self._phone = check_phone(value)

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        self._email = check_email(value)


class SiteManager(Person):
    """The person who looks after one allotment site."""

    def __str__(self):
        return f"{self.name} ({self.phone}, {self.email})"


class PlotHolder(Person):
    """Parent class for all plot holders.

    Do not create a PlotHolder directly. Use StandardMember or
    ConcessionaryMember. Each child class must define get_member_type().
    """

    MAX_PLOTS = 2   # allocation rule: one person can hold at most 2 plots

    def __init__(self, person_id, name, phone, email, address):
        super().__init__(person_id, name, phone, email)
        self.address = address
        self.plot_ids = []      # IDs of the plots allocated to this person

    def can_take_another_plot(self):
        return len(self.plot_ids) < self.MAX_PLOTS

    def add_plot(self, plot_id):
        if not self.can_take_another_plot():
            raise OperationNotAllowedError(
                f"{self.name} already has the maximum of {self.MAX_PLOTS} plots.")
        self.plot_ids.append(plot_id)

    def remove_plot(self, plot_id):
        if plot_id in self.plot_ids:
            self.plot_ids.remove(plot_id)

    @property
    def address(self):
        return self._address

    @address.setter
    def address(self, value):
        self._address = check_text(value, "Address")

    def get_member_type(self):
        raise NotImplementedError("Child classes must return their member type.")

    def get_discount_rate(self):
        """Discount on the plot rent, e.g. 0.5 means 50% off (used on Day 3)."""
        raise NotImplementedError("Child classes must return their discount rate.")

    def __str__(self):
        return (f"{self.person_id:<6} {self.name:<20} {self.get_member_type():<14} "
                f"{self.phone:<15} {self.email}")


class StandardMember(PlotHolder):
    """A normal plot holder who pays the full charge."""

    def get_member_type(self):
        return "Standard"

    def get_discount_rate(self):
        return 0.0


class ConcessionaryMember(PlotHolder):
    """A plot holder who gets 50% off the plot rent."""

    CONCESSION_TYPES = ("Senior", "Student", "Unemployed")
    DISCOUNT_RATE = 0.5

    def __init__(self, person_id, name, phone, email, address, concession_type):
        super().__init__(person_id, name, phone, email, address)
        self.concession_type = concession_type

    @property
    def concession_type(self):
        return self._concession_type

    @concession_type.setter
    def concession_type(self, value):
        value = check_text(value, "Concession type").title()
        if value not in self.CONCESSION_TYPES:
            raise ValidationError("Concession type must be one of: "
                                  + ", ".join(self.CONCESSION_TYPES) + ".")
        self._concession_type = value

    def get_member_type(self):
        return "Concessionary"

    def get_discount_rate(self):
        return self.DISCOUNT_RATE

    def __str__(self):
        return super().__str__() + f"  ({self.concession_type})"


# ------------------------------------------------------------------
# Plots and sites
# ------------------------------------------------------------------

class Plot:
    """One allotment plot inside a site."""

    def __init__(self, plot_id, site_id, size, location):
        self.plot_id = plot_id
        self.site_id = site_id
        self.size = size              # square metres
        self.location = location      # e.g. "Row A, No. 3"
        self.status = PlotStatus.VACANT
        self.holder_id = None         # ID of the plot holder using this plot

    @property
    def size(self):
        return self._size

    @size.setter
    def size(self, value):
        self._size = check_positive_number(value, "Plot size")

    @property
    def location(self):
        return self._location

    @location.setter
    def location(self, value):
        self._location = check_text(value, "Plot location")

    def is_vacant(self):
        return self.status == PlotStatus.VACANT

    def occupy(self, holder_id):
        if not self.is_vacant():
            raise OperationNotAllowedError(f"Plot {self.plot_id} is already occupied.")
        self.status = PlotStatus.OCCUPIED
        self.holder_id = holder_id

    def release(self):
        self.status = PlotStatus.VACANT
        self.holder_id = None

    def __str__(self):
        return (f"{self.plot_id:<6} {self.site_id:<6} {self.size:>9.1f}  "
                f"{self.location:<18} {self.status.value:<9} {self.holder_id or '-'}")


class AllotmentSite:
    """An allotment site. It owns its plots (composition) and has a manager."""

    def __init__(self, site_id, name, location, description, manager):
        self.site_id = site_id
        self.name = name
        self.location = location
        self.description = str(description).strip()
        self.manager = manager          # a SiteManager object
        self.plots = {}                 # plot_id -> Plot
        self.facilities = set()         # a set stops duplicate facility names

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = check_text(value, "Site name")

    @property
    def location(self):
        return self._location

    @location.setter
    def location(self, value):
        self._location = check_text(value, "Site location")

    # --- plots ---
    def add_plot(self, plot):
        self.plots[plot.plot_id] = plot

    def remove_plot(self, plot_id):
        if plot_id not in self.plots:
            raise NotFoundError(f"Plot {plot_id} is not in site {self.site_id}.")
        del self.plots[plot_id]

    def count_plots(self):
        return len(self.plots)

    def count_vacant_plots(self):
        return len([plot for plot in self.plots.values() if plot.is_vacant()])

    def count_occupied_plots(self):
        return self.count_plots() - self.count_vacant_plots()

    # --- shared facilities ---
    def add_facility(self, facility):
        self.facilities.add(check_text(facility, "Facility name").title())

    def remove_facility(self, facility):
        facility = check_text(facility, "Facility name").title()
        if facility not in self.facilities:
            raise NotFoundError(f"{facility} is not a facility at this site.")
        self.facilities.remove(facility)

    def __str__(self):
        return (f"{self.site_id:<6} {self.name:<24} {self.location:<18} "
                f"{self.count_plots():>5}")


# ------------------------------------------------------------------
# Allocations (Day 2)
# ------------------------------------------------------------------

class Allocation:
    """Links one plot holder to one plot, with the date the allocation started."""

    def __init__(self, allocation_id, holder, plot, allocation_date):
        self.allocation_id = allocation_id
        self.holder = holder                    # a PlotHolder object
        self.plot = plot                        # a Plot object
        self.allocation_date = allocation_date  # text, YYYY-MM-DD

    @property
    def allocation_date(self):
        return self._allocation_date

    @allocation_date.setter
    def allocation_date(self, value):
        self._allocation_date = check_date(value, "Allocation date")

    def __str__(self):
        return (f"{self.allocation_id:<6} {self.holder.person_id:<7} {self.holder.name:<20} "
                f"{self.plot.plot_id:<6} {self.plot.site_id:<6} {self.allocation_date}")


# ------------------------------------------------------------------
# Announcements (Day 4)
# ------------------------------------------------------------------

class AnnouncementType(Enum):
    MAINTENANCE = "Maintenance"
    EVENT = "Event"
    FACILITY_CLOSURE = "Facility closure"
    OTHER = "Other"


class Announcement:
    """A notice for the plot holders of one site."""

    def __init__(self, announcement_id, site_id, title, description, publication_date,
                 announcement_type):
        self.announcement_id = announcement_id
        self.site_id = site_id
        self.title = title
        self.description = description
        self.publication_date = publication_date
        self.announcement_type = announcement_type

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        self._title = check_text(value, "Title")

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = check_text(value, "Description")

    @property
    def publication_date(self):
        return self._publication_date

    @publication_date.setter
    def publication_date(self, value):
        self._publication_date = check_date(value, "Publication date")

    @property
    def announcement_type(self):
        return self._announcement_type

    @announcement_type.setter
    def announcement_type(self, value):
        if not isinstance(value, AnnouncementType):
            raise ValidationError("Please choose a valid announcement type.")
        self._announcement_type = value

    def get_full_text(self):
        return (f"[{self.announcement_id}] {self.title}\n"
                f"Site: {self.site_id}   Date: {self.publication_date}   "
                f"Type: {self.announcement_type.value}\n"
                f"{self.description}")

    def __str__(self):
        return (f"{self.announcement_id:<6} {self.site_id:<6} {self.publication_date:<11} "
                f"{self.announcement_type.value:<17} {self.title}")
