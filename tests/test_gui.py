"""
test_gui.py
Tests for the Tkinter window (Day 5).
Run from the project folder with:  python -m unittest -v

The window is kept hidden. unittest.mock fills in the pop-up forms
(GreenRootsGUI.ask) and answers the Yes/No and error pop-ups.
If Tkinter cannot open a window on this computer, these tests are skipped.
"""

import unittest
from unittest.mock import patch

from billing import PaymentStatus
from models import AnnouncementType
from sample_data import load_sample_data
from system import AllotmentSystem

try:
    import tkinter as tk
    from gui import GreenRootsGUI
    test_root = tk.Tk()
    test_root.destroy()
    TK_AVAILABLE = True
except Exception:          # no Tkinter or no screen available
    TK_AVAILABLE = False


@unittest.skipUnless(TK_AVAILABLE, "A Tkinter window cannot be opened on this computer")
class TestGUI(unittest.TestCase):

    def setUp(self):
        self.system = AllotmentSystem()
        load_sample_data(self.system)
        self.root = tk.Tk()
        self.root.withdraw()                  # keep the window hidden during tests
        self.app = GreenRootsGUI(self.root, self.system)

    def tearDown(self):
        self.root.destroy()

    def output(self):
        return self.app.output.get("1.0", "end")

    def answer_forms(self, *forms):
        """Pretend the user filled in these pop-up forms, in this order."""
        return patch.object(GreenRootsGUI, "ask", side_effect=list(forms))

    # --- the window ---

    def test_window_has_a_tab_for_every_part(self):
        tabs = {name.split(":")[0] for name in self.app.actions}
        self.assertEqual(tabs, {"Sites", "Plots", "Plot holders", "Allocations",
                                "Charges and payments", "Reports", "Announcements"})
        self.assertIn("GREENROOTS - OVERALL SUMMARY", self.output())

    def test_every_button_is_safe_when_the_form_is_cancelled(self):
        with patch.object(GreenRootsGUI, "ask", return_value=None), \
                patch("gui.messagebox.askyesno", return_value=False), \
                patch("gui.messagebox.showerror") as error_popup:
            for action in self.app.actions.values():
                self.app.run(action)
        error_popup.assert_not_called()

    # --- forms that change data ---

    def test_add_site(self):
        with self.answer_forms(["Hilltop Allotments", "Hounslow", "", "Hamza Sheikh",
                                "07700 900444", "hamza@example.com"]):
            self.app.run(self.app.add_site)
        self.assertEqual(self.system.get_site("S003").name, "Hilltop Allotments")
        self.assertIn("Site added with ID S003", self.output())

    def test_cancel_changes_nothing(self):
        with self.answer_forms(None):
            self.app.run(self.app.add_site)
        self.assertEqual(len(self.system.sites), 2)

    def test_allocate_plot_using_drop_down_text(self):
        with self.answer_forms(["H001 - Saqlain Abbas", "P003 - S001, Row B, No. 1 (250 m2)", "2026-12-07"]):
            self.app.run(self.app.allocate_plot)
        self.assertEqual(self.system.get_plot("P003").holder_id, "H001")

    def test_change_allocation_keeping_the_plot(self):
        with self.answer_forms(["A001 - Saqlain Abbas, plot P001"], ["Keep the current plot", "2026-03-05"]):
            self.app.run(self.app.change_allocation)
        allocation = self.system.get_allocation("A001")
        self.assertEqual(allocation.allocation_date, "2026-03-05")
        self.assertEqual(allocation.plot.plot_id, "P001")

    def test_make_payment_shows_receipt(self):
        with self.answer_forms(["C003 - Muhammad Usman"], ["Cash", "", "2026-12-07"]), \
                patch("gui.messagebox.askyesno", return_value=True):
            self.app.run(self.app.make_payment)
        self.assertEqual(self.system.get_charge("C003").get_status(), PaymentStatus.PAID)
        self.assertIn("PAYMENT RECEIPT", self.output())

    def test_saying_no_to_payment_takes_no_money(self):
        with self.answer_forms(["C003 - Muhammad Usman"], ["Cash", "", "2026-12-07"]), \
                patch("gui.messagebox.askyesno", return_value=False):
            self.app.run(self.app.make_payment)
        self.assertEqual(self.system.get_charge("C003").get_status(), PaymentStatus.UNPAID)

    def test_add_announcement(self):
        with self.answer_forms(["S002 - Riverside Gardens", "Plot inspection", "Inspections on Monday.",
                                "2026-12-07", "Event"]):
            self.app.run(self.app.add_announcement)
        announcement = self.system.get_announcement("N004")
        self.assertEqual(announcement.announcement_type, AnnouncementType.EVENT)

    # --- errors are shown in a pop-up, not a crash ---

    def test_wrong_input_shows_error_popup(self):
        with self.answer_forms(["S001 - Oakfield Allotments", "abc", "Row C"]), \
                patch("gui.messagebox.showerror") as error_popup:
            self.app.run(self.app.add_plot)
        error_popup.assert_called_once()
        self.assertIn("Plot size must be a number.", error_popup.call_args[0][1])
        self.assertEqual(len(self.system.plots), 5)

    def test_declined_card_shows_error_popup(self):
        with self.answer_forms(["C003 - Muhammad Usman"], ["Card", "4111 1111 1111 0000", "2026-12-07"]), \
                patch("gui.messagebox.askyesno", return_value=True), \
                patch("gui.messagebox.showerror") as error_popup:
            self.app.run(self.app.make_payment)
        self.assertIn("declined", error_popup.call_args[0][1])
        self.assertEqual(self.system.get_charge("C003").get_status(), PaymentStatus.UNPAID)

    # --- reports ---

    def test_report_buttons_show_reports(self):
        self.app.run(self.app.report_outstanding)
        self.assertIn("OUTSTANDING BALANCES", self.output())
        with self.answer_forms(["S002 - Riverside Gardens"]):
            self.app.run(self.app.report_site)
        self.assertIn("SITE SUMMARY: Riverside Gardens", self.output())


if __name__ == "__main__":
    unittest.main()
