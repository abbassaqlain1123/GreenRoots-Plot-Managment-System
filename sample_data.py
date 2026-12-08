"""
sample_data.py
Creates some example records so the app is not empty when it starts.
All phone numbers, emails and card numbers are made up.
"""

from billing import PaymentMethod
from models import AnnouncementType


def load_sample_data(system):
    oakfield = system.add_site("Oakfield Allotments", "Twickenham", "Large site next to the park",
                               "Saqlain Abbas", "07700 900111", "saqlain.abbas@greenroots.org")
    riverside = system.add_site("Riverside Gardens", "Richmond", "Small site by the river",
                                "Saqlain Abbas", "07700 900111", "saqlain.abbas@greenroots.org")

    system.add_facility(oakfield.site_id, "Tool shed")
    system.add_facility(oakfield.site_id, "Water tap")
    system.add_facility(oakfield.site_id, "Compost area")
    system.add_facility(riverside.site_id, "Water tap")

    system.add_plot(oakfield.site_id, 250, "Row A, No. 1")
    system.add_plot(oakfield.site_id, 125, "Row A, No. 2")
    system.add_plot(oakfield.site_id, 250, "Row B, No. 1")
    system.add_plot(riverside.site_id, 100, "Row A, No. 1")
    system.add_plot(riverside.site_id, 200, "Row A, No. 2")

    system.add_plot_holder("standard", "Saqlain Abbas", "07700 900301",
                           "saqlain.abbas@example.com", "12 Elm Road, Twickenham")
    system.add_plot_holder("standard", "Ayesha Khan", "07700 900302",
                           "ayesha.khan@example.com", "5 Mill Lane, Richmond")
    system.add_plot_holder("concessionary", "Muhammad Usman", "07700 900303",
                           "muhammad.usman@example.com", "8 Oak Close, Twickenham", "Senior")

    # Day 2: some plots are already allocated
    system.allocate_plot("H001", "P001", "2026-03-01")
    system.allocate_plot("H002", "P002", "2026-05-10")
    system.allocate_plot("H003", "P004", "2026-04-15")

    # Day 3: charges for 2026 and some payments
    system.create_charge("P001", "2026", 1)     # Saqlain: one-off
    system.create_charge("P002", "2026", 3)     # Ayesha: 3 instalments
    system.create_charge("P004", "2026", 1)     # Usman: concessionary, one-off

    system.make_payment("C001", 115.00, "2026-04-01", PaymentMethod.CARD, "4111 1111 1111 1111")
    system.make_payment("C002", 21.67, "2026-06-01", PaymentMethod.CASH)

    # Day 4: announcements
    system.add_announcement(oakfield.site_id, "Water supply off for repairs",
                            "The water tap will be turned off on 20 and 21 November while "
                            "the pipe is repaired. - Saqlain Abbas, Site Manager",
                            "2026-11-15", AnnouncementType.FACILITY_CLOSURE)
    system.add_announcement(oakfield.site_id, "Winter clean-up day",
                            "Join us on Saturday 12 December at 10am to tidy the paths "
                            "and the compost area. - Saqlain Abbas, Site Manager",
                            "2026-12-01", AnnouncementType.EVENT)
    system.add_announcement(riverside.site_id, "Hedge trimming",
                            "The hedge along the river path will be trimmed next week. "
                            "Please keep the path clear. - Saqlain Abbas, Site Manager",
                            "2026-11-28", AnnouncementType.MAINTENANCE)
