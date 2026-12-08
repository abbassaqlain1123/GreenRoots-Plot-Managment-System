"""
test_day4.py
Tests for Day 4: announcements, reports, and whole-application tests.
Run from the project folder with:  python -m unittest -v

The TestWholeApplication tests run the real menu. unittest.mock replaces
input() with a list of typed answers and collects everything print() shows.
"""

import unittest
from unittest.mock import patch

from billing import PaymentMethod, PaymentStatus
from exceptions import NotFoundError, ValidationError
from menu import Menu
from models import AnnouncementType
from reports import ReportGenerator
from sample_data import load_sample_data
from system import AllotmentSystem


class TestAnnouncements(unittest.TestCase):

    def setUp(self):
        self.system = AllotmentSystem()
        self.system.add_site("Oakfield", "Twickenham", "", "Saqlain Abbas", "07700 900111", "saqlain@test.com")
        self.system.add_site("Riverside", "Richmond", "", "Bilal Ahmed", "07700 900222", "bilal@test.com")

    def add(self, site_id="S001", title="Clean-up day", date="2026-12-01", kind=AnnouncementType.EVENT):
        return self.system.add_announcement(site_id, title, "Please come and help.", date, kind)

    def test_add_announcement(self):
        announcement = self.add()
        self.assertEqual(announcement.announcement_id, "N001")
        self.assertEqual(announcement.site_id, "S001")
        self.assertEqual(announcement.announcement_type, AnnouncementType.EVENT)

    def test_empty_title_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.add(title="  ")

    def test_bad_date_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.add(date="1st December")

    def test_invalid_type_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.add(kind="Party")

    def test_announcement_for_missing_site_is_rejected(self):
        with self.assertRaises(NotFoundError):
            self.add(site_id="S999")

    def test_list_is_newest_first(self):
        self.add(title="Old", date="2026-01-10")
        self.add(title="New", date="2026-11-30")
        self.add(title="Middle", date="2026-06-15")
        titles = [announcement.title for announcement in self.system.list_announcements()]
        self.assertEqual(titles, ["New", "Middle", "Old"])

    def test_list_for_one_site(self):
        self.add(site_id="S001", title="For Oakfield")
        self.add(site_id="S002", title="For Riverside")
        titles = [a.title for a in self.system.list_announcements_for_site("S002")]
        self.assertEqual(titles, ["For Riverside"])

    def test_update_announcement(self):
        announcement = self.add()
        self.system.update_announcement("N001", title="Clean-up moved",
                                        announcement_type=AnnouncementType.OTHER)
        self.assertEqual(announcement.title, "Clean-up moved")
        self.assertEqual(announcement.announcement_type, AnnouncementType.OTHER)
        self.assertEqual(announcement.publication_date, "2026-12-01")     # blank kept old value

    def test_remove_announcement(self):
        self.add()
        self.system.remove_announcement("n001")
        with self.assertRaises(NotFoundError):
            self.system.get_announcement("N001")

    def test_removing_site_removes_its_announcements(self):
        self.add(site_id="S001")
        self.add(site_id="S002")
        self.system.remove_site("S001")
        self.assertEqual([a.site_id for a in self.system.list_announcements()], ["S002"])


class TestReports(unittest.TestCase):
    """Reports are checked against the known sample data."""

    def setUp(self):
        self.system = AllotmentSystem()
        load_sample_data(self.system)
        self.reports = ReportGenerator(self.system)

    def test_overall_summary_numbers(self):
        text = self.reports.overall_summary()
        for part in ["Allotment sites:       2", "(occupied 3, vacant 2)", "Plot holders:          3",
                     "total £205.00", "total £136.67", "Total outstanding:     £68.33"]:
            self.assertIn(part, text)

    def test_site_summary(self):
        text = self.reports.site_summary("s001")
        for part in ["Oakfield Allotments", "Saqlain Abbas", "67% occupied",
                     "£43.33 outstanding", "Winter clean-up day"]:
            self.assertIn(part, text)

    def test_site_summary_for_missing_site(self):
        with self.assertRaises(NotFoundError):
            self.reports.site_summary("S999")

    def test_plots_report_splits_occupied_and_vacant(self):
        text = self.reports.plots_report()
        self.assertIn("Occupied plots (3):", text)
        self.assertIn("Vacant plots (2):", text)

    def test_plot_holders_report_shows_allocations(self):
        text = self.reports.plot_holders_report()
        self.assertIn("Muhammad Usman", text)
        self.assertIn("P004 at S002 (100.0 m2) since 2026-04-15", text)

    def test_charges_report_totals(self):
        text = self.reports.charges_and_payments_report()
        self.assertIn("TXN0002", text)
        self.assertIn("Total paid:         £136.67", text)

    def test_outstanding_report_biggest_debt_first(self):
        text = self.reports.outstanding_balances_report()
        self.assertLess(text.index("Ayesha Khan"), text.index("Muhammad Usman"))
        self.assertNotIn("Saqlain Abbas", text)       # he has paid in full

    def test_outstanding_report_when_all_paid(self):
        self.system.make_payment("C002", 21.67, "2026-07-01", PaymentMethod.CASH)
        self.system.make_payment("C002", 21.66, "2026-08-01", PaymentMethod.CASH)
        self.system.make_payment("C003", 25.00, "2026-07-01", PaymentMethod.CASH)
        self.assertIn("Nobody owes any money.", self.reports.outstanding_balances_report())

    def test_reports_do_not_change_data(self):
        before = (len(self.system.plots), len(self.system.charges), len(self.system.payments))
        self.reports.overall_summary()
        self.reports.site_summary("S002")
        self.reports.outstanding_balances_report()
        after = (len(self.system.plots), len(self.system.charges), len(self.system.payments))
        self.assertEqual(before, after)


class TestWholeApplication(unittest.TestCase):
    """Application-level tests: the real menu with typed answers.
    An empty string "" is pressing Enter (e.g. at 'Press Enter to continue')."""

    def run_app(self, answers):
        system = AllotmentSystem()
        load_sample_data(system)
        printed = []

        def fake_print(*args, **kwargs):
            printed.append(" ".join(str(arg) for arg in args))

        with patch("builtins.input", side_effect=answers), patch("builtins.print", side_effect=fake_print):
            Menu(system).run()
        return system, "\n".join(printed)

    def test_open_report_and_exit(self):
        system, output = self.run_app(["6", "1", "", "0", "0"])
        self.assertIn("GREENROOTS - OVERALL SUMMARY", output)
        self.assertIn("Goodbye!", output)

    def test_add_announcement_through_menu(self):
        answers = ["7", "1", "S002", "Plot inspection", "Inspections on Monday morning.",
                   "2026-12-07", "1", "", "0", "0"]
        system, output = self.run_app(answers)
        self.assertEqual(system.get_announcement("N004").title, "Plot inspection")
        self.assertIn("Announcement N004 added", output)

    def test_allocate_charge_and_pay_through_menu(self):
        answers = ["4", "1", "H001", "P003", "2026-12-07", "", "0",          # allocate P003
                   "5", "2", "P003", "2026", "1", "",                         # create charge C004
                   "7", "C004", "1", "2026-12-07", "y", "", "0",              # pay it in cash
                   "0"]
        system, output = self.run_app(answers)
        self.assertEqual(system.get_plot("P003").holder_id, "H001")
        self.assertEqual(system.get_charge("C004").get_status(), PaymentStatus.PAID)
        self.assertIn("PAYMENT RECEIPT", output)

    def test_wrong_input_does_not_crash_the_app(self):
        answers = ["9",                       # invalid main menu option
                   "1", "3", "S999", "", "0",  # view a site that does not exist
                   "0"]
        system, output = self.run_app(answers)
        self.assertIn("Invalid option", output)
        self.assertIn("Error: No site found with ID 'S999'.", output)
        self.assertIn("Goodbye!", output)

    def test_declined_card_through_menu_takes_no_money(self):
        answers = ["5", "7", "C003", "2", "4111 1111 1111 0000", "2026-12-07", "y", "", "0", "0"]
        system, output = self.run_app(answers)
        self.assertIn("declined", output)
        self.assertEqual(system.get_charge("C003").get_status(), PaymentStatus.UNPAID)


if __name__ == "__main__":
    unittest.main()
