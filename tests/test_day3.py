"""
test_day3.py
Unit tests for Day 3: maintenance charges, payments and receipts.
Run from the project folder with:  python -m unittest -v
"""

import unittest

from billing import OneOffPayment, InstalmentPayment, PaymentMethod, PaymentStatus
from exceptions import (NotFoundError, OperationNotAllowedError,
                        PaymentFailedError, ValidationError)
from system import AllotmentSystem

GOOD_CARD = "4111 1111 1111 1111"
DECLINED_CARD = "4111 1111 1111 0000"


class BillingTestCase(unittest.TestCase):
    """Shared set-up: one site with 3 facilities, 3 plots, 2 plot holders."""

    def setUp(self):
        self.system = AllotmentSystem()
        self.system.add_site("Test Site", "London", "", "Saqlain Abbas", "07700 900123", "saqlain@test.com")
        for facility in ["Water tap", "Tool shed", "Compost area"]:
            self.system.add_facility("S001", facility)
        self.system.add_plot("S001", 250, "Row A")      # P001
        self.system.add_plot("S001", 100, "Row B")      # P002
        self.system.add_plot("S001", 125, "Row C")      # P003 (stays vacant)
        self.ali = self.system.add_plot_holder(
            "standard", "Ali Raza", "07700 900301", "ali@example.com", "1 High St")
        self.usman = self.system.add_plot_holder(
            "concessionary", "Muhammad Usman", "07700 900302", "usman@example.com", "2 High St", "Senior")
        self.system.allocate_plot("H001", "P001", "2026-03-01")
        self.system.allocate_plot("H002", "P002", "2026-03-01")


class TestChargeCalculation(BillingTestCase):

    def test_standard_member_charge(self):
        charge = self.system.create_charge("P001", "2026")
        self.assertEqual(charge.plot_rent, 100.00)        # 250 x 0.40
        self.assertEqual(charge.discount, 0.00)
        self.assertEqual(charge.facilities_levy, 15.00)   # 3 x 5.00
        self.assertEqual(charge.total, 115.00)

    def test_concessionary_member_gets_half_off_rent(self):
        charge = self.system.create_charge("P002", "2026")
        self.assertEqual(charge.plot_rent, 40.00)         # 100 x 0.40
        self.assertEqual(charge.discount, 20.00)          # 50% of rent
        self.assertEqual(charge.total, 35.00)             # 40 - 20 + 15

    def test_discount_rate_is_polymorphic(self):
        self.assertEqual(self.ali.get_discount_rate(), 0.0)
        self.assertEqual(self.usman.get_discount_rate(), 0.5)

    def test_charge_keeps_amounts_if_plot_size_changes_later(self):
        charge = self.system.create_charge("P001", "2026")
        self.system.update_plot("P001", size="500")
        self.assertEqual(charge.total, 115.00)

    def test_breakdown_text_shows_all_parts(self):
        text = self.system.create_charge("P002", "2026").get_breakdown_text()
        for part in ["Plot rent", "Concession discount", "Facilities levy", "Total", "Outstanding"]:
            self.assertIn(part, text)


class TestChargeRules(BillingTestCase):

    def test_cannot_charge_vacant_plot(self):
        with self.assertRaises(OperationNotAllowedError):
            self.system.create_charge("P003", "2026")

    def test_one_charge_per_plot_per_year(self):
        self.system.create_charge("P001", "2026")
        with self.assertRaises(OperationNotAllowedError):
            self.system.create_charge("P001", "2026")
        self.system.create_charge("P001", "2027")       # a different year is fine
        self.assertEqual(len(self.system.charges), 2)

    def test_invalid_year_is_rejected(self):
        for bad_year in ["26", "abcd", "1999", ""]:
            with self.assertRaises(ValidationError):
                self.system.create_charge("P001", bad_year)

    def test_invalid_instalments_are_rejected(self):
        for bad_plan in [0, 5, "two"]:
            with self.assertRaises(ValidationError):
                self.system.create_charge("P001", "2026", bad_plan)

    def test_create_charges_for_year_only_charges_allocated_plots(self):
        created = self.system.create_charges_for_year("2026")
        self.assertEqual([charge.plot_id for charge in created], ["P001", "P002"])

    def test_create_charges_for_year_skips_existing_charges(self):
        self.system.create_charge("P001", "2026")
        created = self.system.create_charges_for_year("2026")
        self.assertEqual([charge.plot_id for charge in created], ["P002"])

    def test_missing_charge_raises_error(self):
        with self.assertRaises(NotFoundError):
            self.system.get_charge("C999")


class TestPayments(BillingTestCase):

    def test_one_off_payment_pays_in_full(self):
        charge = self.system.create_charge("P001", "2026", 1)
        payment = self.system.make_payment(charge.charge_id, 115.00, "2026-04-01", PaymentMethod.CASH)
        self.assertIsInstance(payment, OneOffPayment)
        self.assertEqual(payment.reference, "TXN0001")
        self.assertEqual(charge.get_status(), PaymentStatus.PAID)
        self.assertEqual(charge.get_outstanding(), 0.0)

    def test_wrong_amount_is_rejected(self):
        charge = self.system.create_charge("P001", "2026", 1)
        with self.assertRaises(ValidationError):
            self.system.make_payment(charge.charge_id, 50.00, "2026-04-01", PaymentMethod.CASH)
        self.assertEqual(charge.payments, [])

    def test_instalments_add_up_exactly_to_total(self):
        # 65.00 / 3 = 21.67 + 21.67 + 21.66 (last one pays what is left)
        self.system.update_plot("P001", size="125")     # rent 50 + levy 15 = 65
        charge = self.system.create_charge("P001", "2026", 3)
        amounts = []
        for day in ["2026-04-01", "2026-05-01", "2026-06-01"]:
            due = charge.get_amount_due_now()
            payment = self.system.make_payment(charge.charge_id, due, day, PaymentMethod.CASH)
            self.assertIsInstance(payment, InstalmentPayment)
            amounts.append(payment.amount)
        self.assertEqual(amounts, [21.67, 21.67, 21.66])
        self.assertEqual(charge.get_status(), PaymentStatus.PAID)

    def test_part_paid_status(self):
        charge = self.system.create_charge("P001", "2026", 2)
        self.system.make_payment(charge.charge_id, 57.50, "2026-04-01", PaymentMethod.CASH)
        self.assertEqual(charge.get_status(), PaymentStatus.PART_PAID)
        self.assertEqual(charge.get_outstanding(), 57.50)

    def test_cannot_pay_a_paid_charge(self):
        charge = self.system.create_charge("P001", "2026", 1)
        self.system.make_payment(charge.charge_id, 115.00, "2026-04-01", PaymentMethod.CASH)
        with self.assertRaises(OperationNotAllowedError):
            self.system.make_payment(charge.charge_id, 1.00, "2026-04-02", PaymentMethod.CASH)

    def test_card_payment_stores_only_last_four_digits(self):
        charge = self.system.create_charge("P001", "2026", 1)
        payment = self.system.make_payment(charge.charge_id, 115.00, "2026-04-01",
                                           PaymentMethod.CARD, GOOD_CARD)
        self.assertEqual(payment.card_last4, "1111")
        self.assertEqual(payment.get_method_text(), "Card ending 1111")

    def test_declined_card_records_nothing(self):
        charge = self.system.create_charge("P001", "2026", 1)
        with self.assertRaises(PaymentFailedError):
            self.system.make_payment(charge.charge_id, 115.00, "2026-04-01",
                                     PaymentMethod.CARD, DECLINED_CARD)
        self.assertEqual(charge.payments, [])
        self.assertEqual(self.system.payments, {})
        self.assertEqual(charge.get_outstanding(), 115.00)

    def test_invalid_card_number_is_rejected(self):
        charge = self.system.create_charge("P001", "2026", 1)
        with self.assertRaises(ValidationError):
            self.system.make_payment(charge.charge_id, 115.00, "2026-04-01", PaymentMethod.CARD, "1234")

    def test_invalid_payment_date_records_nothing(self):
        charge = self.system.create_charge("P001", "2026", 1)
        with self.assertRaises(ValidationError):
            self.system.make_payment(charge.charge_id, 115.00, "01/04/2026", PaymentMethod.CASH)
        self.assertEqual(charge.payments, [])

    def test_failed_payment_does_not_waste_a_reference(self):
        charge = self.system.create_charge("P001", "2026", 1)
        with self.assertRaises(PaymentFailedError):
            self.system.make_payment(charge.charge_id, 115.00, "2026-04-01",
                                     PaymentMethod.CARD, DECLINED_CARD)
        payment = self.system.make_payment(charge.charge_id, 115.00, "2026-04-01", PaymentMethod.CASH)
        self.assertEqual(payment.reference, "TXN0001")


class TestPlansBalancesAndReceipts(BillingTestCase):

    def test_change_plan_before_payments(self):
        charge = self.system.create_charge("P001", "2026", 1)
        self.system.change_payment_plan(charge.charge_id, 4)
        self.assertEqual(charge.instalments, 4)

    def test_cannot_change_plan_after_payment(self):
        charge = self.system.create_charge("P001", "2026", 2)
        self.system.make_payment(charge.charge_id, 57.50, "2026-04-01", PaymentMethod.CASH)
        with self.assertRaises(OperationNotAllowedError):
            self.system.change_payment_plan(charge.charge_id, 1)

    def test_holder_balance_adds_up_all_charges(self):
        self.system.create_charge("P001", "2026")
        self.system.create_charge("P001", "2027")
        self.assertEqual(self.system.get_holder_balance("H001"), 230.00)

    def test_cannot_remove_holder_who_owes_money(self):
        charge = self.system.create_charge("P001", "2026", 1)
        self.system.remove_allocation("A001")
        with self.assertRaises(OperationNotAllowedError):
            self.system.remove_plot_holder("H001")
        self.system.make_payment(charge.charge_id, 115.00, "2026-04-01", PaymentMethod.CASH)
        self.system.remove_plot_holder("H001")          # allowed once paid
        self.assertNotIn("H001", self.system.plot_holders)

    def test_receipt_shows_payment_details(self):
        charge = self.system.create_charge("P001", "2026", 2)
        payment = self.system.make_payment(charge.charge_id, 57.50, "2026-04-01",
                                           PaymentMethod.CARD, GOOD_CARD)
        text = str(self.system.get_receipt(payment.reference))
        for part in ["TXN0001", "Ali Raza", "Instalment 1 of 2", "Card ending 1111",
                     "£57.50", "Balance after:    £57.50"]:
            self.assertIn(part, text)

    def test_receipt_can_be_reprinted_by_lowercase_reference(self):
        charge = self.system.create_charge("P001", "2026", 1)
        self.system.make_payment(charge.charge_id, 115.00, "2026-04-01", PaymentMethod.CASH)
        self.assertIn("TXN0001", str(self.system.get_receipt("txn0001")))

    def test_payment_history_for_holder(self):
        first = self.system.create_charge("P001", "2026", 1)
        second = self.system.create_charge("P002", "2026", 1)
        self.system.make_payment(first.charge_id, 115.00, "2026-04-01", PaymentMethod.CASH)
        self.system.make_payment(second.charge_id, 35.00, "2026-04-02", PaymentMethod.CASH)
        history = self.system.list_payments_for_holder("H001")
        self.assertEqual([payment.reference for payment in history], ["TXN0001"])


if __name__ == "__main__":
    unittest.main()
