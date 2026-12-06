"""
sample_data.py
Creates some example records so the app is not empty when it starts.
All names, phone numbers, emails and card numbers are made up.
"""

from billing import PaymentMethod


def load_sample_data(system):
    oakfield = system.add_site("Oakfield Allotments", "Twickenham", "Large site next to the park",
                               "Sarah Khan", "07700 900111", "sarah.khan@greenroots.org")
    riverside = system.add_site("Riverside Gardens", "Richmond", "Small site by the river",
                                "Tom Evans", "07700 900222", "tom.evans@greenroots.org")

    system.add_facility(oakfield.site_id, "Tool shed")
    system.add_facility(oakfield.site_id, "Water tap")
    system.add_facility(oakfield.site_id, "Compost area")
    system.add_facility(riverside.site_id, "Water tap")

    system.add_plot(oakfield.site_id, 250, "Row A, No. 1")
    system.add_plot(oakfield.site_id, 125, "Row A, No. 2")
    system.add_plot(oakfield.site_id, 250, "Row B, No. 1")
    system.add_plot(riverside.site_id, 100, "Row A, No. 1")
    system.add_plot(riverside.site_id, 200, "Row A, No. 2")

    system.add_plot_holder("standard", "Ali Raza", "07700 900301",
                           "ali.raza@example.com", "12 Elm Road, Twickenham")
    system.add_plot_holder("standard", "Emma Brown", "07700 900302",
                           "emma.brown@example.com", "5 Mill Lane, Richmond")
    system.add_plot_holder("concessionary", "John Smith", "07700 900303",
                           "john.smith@example.com", "8 Oak Close, Twickenham", "Senior")

    # Day 2: some plots are already allocated
    system.allocate_plot("H001", "P001", "2026-03-01")
    system.allocate_plot("H002", "P002", "2026-05-10")
    system.allocate_plot("H003", "P004", "2026-04-15")

    # Day 3: charges for 2026 and some payments
    system.create_charge("P001", "2026", 1)     # Ali: one-off
    system.create_charge("P002", "2026", 3)     # Emma: 3 instalments
    system.create_charge("P004", "2026", 1)     # John: concessionary, one-off

    system.make_payment("C001", 115.00, "2026-04-01", PaymentMethod.CARD, "4111 1111 1111 1111")
    system.make_payment("C002", 21.67, "2026-06-01", PaymentMethod.CASH)
