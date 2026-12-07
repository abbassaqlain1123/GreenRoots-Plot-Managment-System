"""
test_day2.py
Unit tests for Day 2: plot allocations and date checking.
Run from the project folder with:  python -m unittest -v
"""

import unittest

from exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from models import PlotStatus
from system import AllotmentSystem
from validation import check_date


class TestDateValidation(unittest.TestCase):

    def test_valid_date_is_accepted(self):
        self.assertEqual(check_date("2026-03-15"), "2026-03-15")

    def test_leap_day_is_accepted_in_leap_year(self):
        self.assertEqual(check_date("2028-02-29"), "2028-02-29")

    def test_leap_day_is_rejected_in_normal_year(self):
        with self.assertRaises(ValidationError):
            check_date("2026-02-29")

    def test_wrong_format_is_rejected(self):
        for bad_date in ["15/03/2026", "2026-3-15", "hello", "", "2026-03-15-01"]:
            with self.assertRaises(ValidationError):
                check_date(bad_date)

    def test_invalid_month_and_day_are_rejected(self):
        for bad_date in ["2026-13-01", "2026-00-10", "2026-04-31", "2026-01-00"]:
            with self.assertRaises(ValidationError):
                check_date(bad_date)


class TestAllocations(unittest.TestCase):

    def setUp(self):
        self.system = AllotmentSystem()
        self.system.add_site("Test Site", "London", "", "Saqlain Abbas", "07700 900123", "saqlain@test.com")
        self.plot1 = self.system.add_plot("S001", 250, "Row A")
        self.plot2 = self.system.add_plot("S001", 125, "Row B")
        self.plot3 = self.system.add_plot("S001", 100, "Row C")
        self.ali = self.system.add_plot_holder(
            "standard", "Ali Raza", "07700 900301", "ali@example.com", "1 High St")
        self.ayesha = self.system.add_plot_holder(
            "standard", "Ayesha Khan", "07700 900302", "ayesha@example.com", "2 High St")

    # --- creating allocations ---

    def test_allocate_vacant_plot(self):
        allocation = self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.assertEqual(allocation.allocation_id, "A001")
        self.assertEqual(self.plot1.status, PlotStatus.OCCUPIED)
        self.assertEqual(self.plot1.holder_id, "H001")
        self.assertIn("P001", self.ali.plot_ids)
        self.assertIn("A001", self.system.allocations)

    def test_cannot_allocate_occupied_plot(self):
        self.system.allocate_plot("H001", "P001", "2026-03-01")
        with self.assertRaises(OperationNotAllowedError):
            self.system.allocate_plot("H002", "P001", "2026-03-02")
        self.assertEqual(self.ayesha.plot_ids, [])

    def test_holder_cannot_have_more_than_max_plots(self):
        self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.system.allocate_plot("H001", "P002", "2026-03-01")
        with self.assertRaises(OperationNotAllowedError):
            self.system.allocate_plot("H001", "P003", "2026-03-01")
        self.assertTrue(self.plot3.is_vacant())

    def test_invalid_date_changes_nothing(self):
        with self.assertRaises(ValidationError):
            self.system.allocate_plot("H001", "P001", "2026-02-30")
        self.assertTrue(self.plot1.is_vacant())
        self.assertEqual(self.ali.plot_ids, [])
        self.assertEqual(self.system.allocations, {})

    def test_failed_allocation_does_not_waste_an_id(self):
        with self.assertRaises(ValidationError):
            self.system.allocate_plot("H001", "P001", "bad date")
        allocation = self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.assertEqual(allocation.allocation_id, "A001")

    def test_missing_holder_or_plot_raises_error(self):
        with self.assertRaises(NotFoundError):
            self.system.allocate_plot("H999", "P001", "2026-03-01")
        with self.assertRaises(NotFoundError):
            self.system.allocate_plot("H001", "P999", "2026-03-01")

    # --- viewing allocations ---

    def test_list_vacant_plots(self):
        self.system.allocate_plot("H001", "P001", "2026-03-01")
        vacant_ids = [plot.plot_id for plot in self.system.list_vacant_plots()]
        self.assertEqual(vacant_ids, ["P002", "P003"])

    def test_list_allocations_for_holder(self):
        self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.system.allocate_plot("H002", "P002", "2026-03-01")
        result = self.system.list_allocations_for_holder("H001")
        self.assertEqual(len(result), 1)
        self.assertIs(result[0].plot, self.plot1)

    # --- changing allocations ---

    def test_move_allocation_to_another_plot(self):
        allocation = self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.system.change_allocation(allocation.allocation_id, new_plot_id="P002")
        self.assertTrue(self.plot1.is_vacant())
        self.assertEqual(self.plot2.holder_id, "H001")
        self.assertEqual(self.ali.plot_ids, ["P002"])
        self.assertIs(allocation.plot, self.plot2)

    def test_cannot_move_to_occupied_plot(self):
        allocation = self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.system.allocate_plot("H002", "P002", "2026-03-01")
        with self.assertRaises(OperationNotAllowedError):
            self.system.change_allocation(allocation.allocation_id, new_plot_id="P002")
        self.assertIs(allocation.plot, self.plot1)
        self.assertEqual(self.plot2.holder_id, "H002")

    def test_change_allocation_date(self):
        allocation = self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.system.change_allocation(allocation.allocation_id, new_date="2026-06-01")
        self.assertEqual(allocation.allocation_date, "2026-06-01")

    def test_bad_date_with_move_changes_nothing(self):
        allocation = self.system.allocate_plot("H001", "P001", "2026-03-01")
        with self.assertRaises(ValidationError):
            self.system.change_allocation(allocation.allocation_id, new_plot_id="P002", new_date="2026-99-01")
        self.assertIs(allocation.plot, self.plot1)
        self.assertTrue(self.plot2.is_vacant())

    # --- removing allocations ---

    def test_remove_allocation_frees_the_plot(self):
        allocation = self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.system.remove_allocation(allocation.allocation_id)
        self.assertTrue(self.plot1.is_vacant())
        self.assertIsNone(self.plot1.holder_id)
        self.assertEqual(self.ali.plot_ids, [])
        self.assertNotIn(allocation.allocation_id, self.system.allocations)

    def test_cannot_remove_holder_with_allocations(self):
        self.system.allocate_plot("H001", "P001", "2026-03-01")
        with self.assertRaises(OperationNotAllowedError):
            self.system.remove_plot_holder("H001")

    def test_can_remove_holder_after_allocation_removed(self):
        allocation = self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.system.remove_allocation(allocation.allocation_id)
        self.system.remove_plot_holder("H001")
        self.assertNotIn("H001", self.system.plot_holders)

    def test_cannot_remove_allocated_plot_or_its_site(self):
        self.system.allocate_plot("H001", "P001", "2026-03-01")
        with self.assertRaises(OperationNotAllowedError):
            self.system.remove_plot("P001")
        with self.assertRaises(OperationNotAllowedError):
            self.system.remove_site("S001")


if __name__ == "__main__":
    unittest.main()
