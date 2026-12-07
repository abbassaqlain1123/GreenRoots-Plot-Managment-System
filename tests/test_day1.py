"""
test_day1.py
Unit tests for Day 1: sites, plots and plot holders.
Run from the project folder with:  python -m unittest -v
"""

import unittest

from exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from models import PlotStatus, StandardMember, ConcessionaryMember
from system import AllotmentSystem


def make_site(system, name="Test Site"):
    return system.add_site(name, "London", "", "Saqlain Abbas", "07700 900123", "saqlain@test.com")


class TestSites(unittest.TestCase):

    def setUp(self):
        self.system = AllotmentSystem()
        self.site = make_site(self.system)

    def test_add_site_creates_id(self):
        self.assertEqual(self.site.site_id, "S001")
        self.assertIn("S001", self.system.sites)

    def test_get_site_works_with_lowercase_id(self):
        self.assertIs(self.system.get_site("s001"), self.site)

    def test_get_missing_site_raises_error(self):
        with self.assertRaises(NotFoundError):
            self.system.get_site("S999")

    def test_empty_site_name_is_rejected(self):
        with self.assertRaises(ValidationError):
            make_site(self.system, name="   ")

    def test_failed_add_does_not_waste_an_id(self):
        with self.assertRaises(ValidationError):
            make_site(self.system, name="")
        self.assertEqual(make_site(self.system, "Second").site_id, "S002")

    def test_update_site_name(self):
        self.system.update_site("S001", name="New Name")
        self.assertEqual(self.site.name, "New Name")

    def test_update_with_blank_keeps_old_value(self):
        self.system.update_site("S001", name="", location="")
        self.assertEqual(self.site.name, "Test Site")
        self.assertEqual(self.site.location, "London")

    def test_change_site_manager(self):
        self.system.change_site_manager("S001", "Bilal Ahmed", "07700 900999", "bilal@test.com")
        self.assertEqual(self.site.manager.name, "Bilal Ahmed")

    def test_remove_site_also_removes_its_plots(self):
        plot = self.system.add_plot("S001", 100, "Row A")
        self.system.remove_site("S001")
        self.assertNotIn("S001", self.system.sites)
        self.assertNotIn(plot.plot_id, self.system.plots)

    def test_cannot_remove_site_with_occupied_plot(self):
        plot = self.system.add_plot("S001", 100, "Row A")
        plot.status = PlotStatus.OCCUPIED
        with self.assertRaises(OperationNotAllowedError):
            self.system.remove_site("S001")

    def test_facilities_have_no_duplicates(self):
        self.system.add_facility("S001", "Water tap")
        self.system.add_facility("S001", "water tap")
        self.assertEqual(len(self.site.facilities), 1)

    def test_remove_missing_facility_raises_error(self):
        with self.assertRaises(NotFoundError):
            self.system.remove_facility("S001", "Swimming pool")


class TestPlots(unittest.TestCase):

    def setUp(self):
        self.system = AllotmentSystem()
        self.site = make_site(self.system)

    def test_add_plot_links_plot_to_site(self):
        plot = self.system.add_plot("S001", 250, "Row A, No. 1")
        self.assertEqual(plot.site_id, "S001")
        self.assertIn(plot.plot_id, self.site.plots)
        self.assertIn(plot.plot_id, self.system.plots)

    def test_new_plot_is_vacant(self):
        plot = self.system.add_plot("S001", 250, "Row A")
        self.assertTrue(plot.is_vacant())

    def test_plot_on_missing_site_raises_error(self):
        with self.assertRaises(NotFoundError):
            self.system.add_plot("S999", 250, "Row A")

    def test_negative_size_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.system.add_plot("S001", -10, "Row A")

    def test_text_size_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.system.add_plot("S001", "big", "Row A")

    def test_update_plot_size(self):
        plot = self.system.add_plot("S001", 250, "Row A")
        self.system.update_plot(plot.plot_id, size="300")
        self.assertEqual(plot.size, 300.0)

    def test_remove_plot(self):
        plot = self.system.add_plot("S001", 250, "Row A")
        self.system.remove_plot(plot.plot_id)
        self.assertNotIn(plot.plot_id, self.system.plots)
        self.assertNotIn(plot.plot_id, self.site.plots)

    def test_cannot_remove_occupied_plot(self):
        plot = self.system.add_plot("S001", 250, "Row A")
        plot.status = PlotStatus.OCCUPIED
        with self.assertRaises(OperationNotAllowedError):
            self.system.remove_plot(plot.plot_id)

    def test_site_counts_vacant_and_occupied(self):
        first = self.system.add_plot("S001", 250, "Row A")
        self.system.add_plot("S001", 100, "Row B")
        first.status = PlotStatus.OCCUPIED
        self.assertEqual(self.site.count_plots(), 2)
        self.assertEqual(self.site.count_occupied_plots(), 1)
        self.assertEqual(self.site.count_vacant_plots(), 1)


class TestPlotHolders(unittest.TestCase):

    def setUp(self):
        self.system = AllotmentSystem()
        self.standard = self.system.add_plot_holder(
            "standard", "Ali Raza", "07700 900301", "ali@example.com", "1 High St")
        self.concession = self.system.add_plot_holder(
            "concessionary", "Muhammad Usman", "07700 900302", "usman@example.com", "2 High St", "senior")

    def test_correct_child_classes_are_created(self):
        self.assertIsInstance(self.standard, StandardMember)
        self.assertIsInstance(self.concession, ConcessionaryMember)

    def test_member_type_is_polymorphic(self):
        self.assertEqual(self.standard.get_member_type(), "Standard")
        self.assertEqual(self.concession.get_member_type(), "Concessionary")

    def test_concession_type_is_tidied(self):
        self.assertEqual(self.concession.concession_type, "Senior")

    def test_invalid_concession_type_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.system.add_plot_holder("concessionary", "Hina Malik", "07700 900303",
                                        "hina@example.com", "3 High St", "Millionaire")

    def test_invalid_email_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.system.add_plot_holder("standard", "Hina Malik", "07700 900303", "hina.example.com", "3 High St")

    def test_invalid_phone_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.system.add_plot_holder("standard", "Hina Malik", "12345", "hina@example.com", "3 High St")

    def test_duplicate_email_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.system.add_plot_holder("standard", "Hamza Sheikh", "07700 900304", "ALI@example.com", "4 High St")

    def test_invalid_member_type_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.system.add_plot_holder("gold", "Hina Malik", "07700 900303", "hina@example.com", "3 High St")

    def test_search_by_name(self):
        results = self.system.search_plot_holders("ali")
        self.assertEqual(results, [self.standard])

    def test_update_phone(self):
        self.system.update_plot_holder("H001", phone="07700 900999")
        self.assertEqual(self.standard.phone, "07700 900999")

    def test_cannot_update_to_another_holders_email(self):
        with self.assertRaises(ValidationError):
            self.system.update_plot_holder("H001", email="usman@example.com")

    def test_remove_plot_holder(self):
        self.system.remove_plot_holder("H001")
        with self.assertRaises(NotFoundError):
            self.system.get_plot_holder("H001")


if __name__ == "__main__":
    unittest.main()
