"""
billing.py
Classes for maintenance charges, payments and receipts (Day 3).

CHARGING RULES (per plot, per year)
-----------------------------------
1. Plot rent       = plot size (m2) x £0.40
2. Concession      = 50% off the plot rent for concessionary members
3. Facilities levy = £5.00 for each shared facility at the plot's site
4. Total           = plot rent - concession + facilities levy

Why: bigger plots use more land, so rent is based on size. The levy pays for
the upkeep of shared facilities (water, sheds, compost), so sites with more
facilities pay a little more. The discount applies to the rent only, because
every plot holder uses the shared facilities equally.

Payments can be one-off (the full amount) or 2, 3 or 4 instalments.
Payment processing is SIMULATED. No real bank is contacted.
"""

from enum import Enum

from exceptions import PaymentFailedError, ValidationError
from validation import check_card_number


class PaymentMethod(Enum):
    CASH = "Cash"
    CARD = "Card"
    BANK_TRANSFER = "Bank transfer"


class PaymentStatus(Enum):
    UNPAID = "Unpaid"
    PART_PAID = "Part paid"
    PAID = "Paid"


def money(amount):
    """Format a number as money, e.g. 21.5 -> '£21.50'."""
    return f"£{amount:,.2f}"


# ------------------------------------------------------------------
# Maintenance charge
# ------------------------------------------------------------------

class MaintenanceCharge:
    """The yearly maintenance charge for one plot.

    The amounts are worked out when the charge is created and then kept,
    so later changes (e.g. a new plot size) do not change a bill already issued.
    """

    RATE_PER_SQ_METRE = 0.40
    LEVY_PER_FACILITY = 5.00
    MAX_INSTALMENTS = 4

    def __init__(self, charge_id, year, plot, holder, facilities_count, instalments=1):
        self.charge_id = charge_id
        self.year = year
        self.plot_id = plot.plot_id
        self.site_id = plot.site_id
        self.plot_size = plot.size
        self.holder = holder                      # the PlotHolder who must pay
        self.facilities_count = facilities_count
        self.instalments = instalments            # 1 = one-off payment
        self.payments = []                        # Payment objects, oldest first

        # The charge breakdown
        self.plot_rent = round(self.plot_size * self.RATE_PER_SQ_METRE, 2)
        self.discount = round(self.plot_rent * holder.get_discount_rate(), 2)
        self.facilities_levy = round(facilities_count * self.LEVY_PER_FACILITY, 2)
        self.total = round(self.plot_rent - self.discount + self.facilities_levy, 2)

    @property
    def instalments(self):
        return self._instalments

    @instalments.setter
    def instalments(self, value):
        try:
            number = int(value)
        except (TypeError, ValueError):
            raise ValidationError("Number of instalments must be a whole number.")
        if number < 1 or number > self.MAX_INSTALMENTS:
            raise ValidationError(f"Number of instalments must be between 1 and {self.MAX_INSTALMENTS}.")
        self._instalments = number

    # --- money ---
    def get_amount_paid(self):
        return round(sum(payment.amount for payment in self.payments), 2)

    def get_outstanding(self):
        return round(self.total - self.get_amount_paid(), 2)

    def is_paid(self):
        return self.get_outstanding() <= 0

    def get_status(self):
        if self.is_paid():
            return PaymentStatus.PAID
        if self.payments:
            return PaymentStatus.PART_PAID
        return PaymentStatus.UNPAID

    def get_instalment_amount(self):
        return round(self.total / self.instalments, 2)

    def get_amount_due_now(self):
        """The amount of the next payment. The last instalment pays whatever is
        left, so rounding pennies are never lost (e.g. 21.67 + 21.67 + 21.66)."""
        if self.is_paid():
            return 0.0
        if len(self.payments) >= self.instalments - 1:
            return self.get_outstanding()
        return self.get_instalment_amount()

    def get_plan_text(self):
        if self.instalments == 1:
            return "One-off payment"
        return f"{self.instalments} instalments of about {money(self.get_instalment_amount())}"

    def get_next_payment_text(self):
        if self.instalments == 1:
            return "one-off payment"
        return f"instalment {len(self.payments) + 1} of {self.instalments}"

    def add_payment(self, payment):
        self.payments.append(payment)
        payment.balance_after = self.get_outstanding()

    # --- display ---
    def get_breakdown_text(self):
        lines = [
            f"Charge {self.charge_id} for {self.year} - {self.holder.name} ({self.holder.person_id}, "
            f"{self.holder.get_member_type()})",
            f"Plot {self.plot_id} at site {self.site_id}",
            f"  Plot rent ({self.plot_size:.1f} m2 x £{self.RATE_PER_SQ_METRE:.2f})".ljust(48)
            + f"{money(self.plot_rent):>10}",
        ]
        if self.discount > 0:
            lines.append(f"  Concession discount ({self.holder.get_discount_rate():.0%} of rent)".ljust(48)
                         + f"{'-' + money(self.discount):>10}")
        lines += [
            f"  Facilities levy ({self.facilities_count} x £{self.LEVY_PER_FACILITY:.2f})".ljust(48)
            + f"{money(self.facilities_levy):>10}",
            "  " + "-" * 55,
            "  Total".ljust(48) + f"{money(self.total):>10}",
            "  Paid so far".ljust(48) + f"{money(self.get_amount_paid()):>10}",
            "  Outstanding".ljust(48) + f"{money(self.get_outstanding()):>10}",
            f"  Status: {self.get_status().value}     Plan: {self.get_plan_text()}",
        ]
        return "\n".join(lines)

    def __str__(self):
        return (f"{self.charge_id:<6} {self.year:<5} {self.holder.person_id:<6} {self.holder.name:<18} "
                f"{self.plot_id:<6} {money(self.total):>8}  {money(self.get_amount_paid()):>8}  "
                f"{money(self.get_outstanding()):>8}  {self.get_status().value}")


# ------------------------------------------------------------------
# Payments
# ------------------------------------------------------------------

class Payment:
    """Parent class for a payment. Use OneOffPayment or InstalmentPayment."""

    def __init__(self, reference, charge, amount, payment_date, method, card_last4=""):
        self.reference = reference          # transaction reference, e.g. TXN0001
        self.charge = charge                # the MaintenanceCharge being paid
        self.amount = amount
        self.payment_date = payment_date    # text, YYYY-MM-DD
        self.method = method                # a PaymentMethod
        self.card_last4 = card_last4        # only the last 4 digits are ever stored
        self.balance_after = None           # set by MaintenanceCharge.add_payment()

    def get_description(self):
        raise NotImplementedError("Child classes must describe the payment.")

    def get_method_text(self):
        if self.method == PaymentMethod.CARD:
            return f"Card ending {self.card_last4}"
        return self.method.value

    def __str__(self):
        return (f"{self.reference:<8} {self.payment_date:<11} {self.charge.holder.person_id:<6} "
                f"{self.charge.charge_id:<6} {self.get_description():<18} "
                f"{self.get_method_text():<17} {money(self.amount):>9}")


class OneOffPayment(Payment):
    def get_description(self):
        return "One-off payment"


class InstalmentPayment(Payment):

    def __init__(self, reference, charge, amount, payment_date, method, card_last4,
                 instalment_number, total_instalments):
        super().__init__(reference, charge, amount, payment_date, method, card_last4)
        self.instalment_number = instalment_number
        self.total_instalments = total_instalments

    def get_description(self):
        return f"Instalment {self.instalment_number} of {self.total_instalments}"


# ------------------------------------------------------------------
# Simulated payment processor
# ------------------------------------------------------------------

class PaymentProcessor:
    """Pretends to contact a bank. No real payment is made.

    For testing, any card number ending in 0000 is declined.
    Only the last 4 digits of a card are returned and stored
    (we never keep full card numbers, for data protection).
    """

    def process(self, method, amount, card_number=""):
        if method == PaymentMethod.CARD:
            card_number = check_card_number(card_number)
            if card_number.endswith("0000"):
                raise PaymentFailedError("The card was declined (simulated). No money was taken.")
            return card_number[-4:]
        return ""


# ------------------------------------------------------------------
# Receipt
# ------------------------------------------------------------------

class Receipt:
    """A payment confirmation built from a Payment object."""

    def __init__(self, payment):
        self.payment = payment

    def __str__(self):
        payment = self.payment
        charge = payment.charge
        width = 46
        return "\n".join([
            "=" * width,
            "GreenRoots Community Association".center(width),
            "PAYMENT RECEIPT".center(width),
            "=" * width,
            f"Transaction ref:  {payment.reference}",
            f"Date:             {payment.payment_date}",
            f"Plot holder:      {charge.holder.name} ({charge.holder.person_id})",
            f"Charge:           {charge.charge_id} - plot {charge.plot_id}, year {charge.year}",
            f"Payment type:     {payment.get_description()}",
            f"Method:           {payment.get_method_text()}",
            f"Amount paid:      {money(payment.amount)}",
            "-" * width,
            f"Charge total:     {money(charge.total)}",
            f"Balance after:    {money(payment.balance_after)}",
            "=" * width,
            "Thank you. (Simulated payment - no real money)".center(width),
        ])
