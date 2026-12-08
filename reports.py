"""
reports.py
Read-only reports that help the site manager oversee the allotments (Day 4).

ReportGenerator only READS data from AllotmentSystem. It never changes it.
Each method returns the report as text, so the menu can print it and the
tests can check it.
"""

from billing import money

LINE = "-" * 70


class ReportGenerator:

    def __init__(self, system):
        self.system = system

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _total_charged(self, charges):
        return round(sum(charge.total for charge in charges), 2)

    def _total_paid(self, charges):
        return round(sum(charge.get_amount_paid() for charge in charges), 2)

    def _total_outstanding(self, charges):
        return round(sum(charge.get_outstanding() for charge in charges), 2)

    def _plot_table(self, plots):
        if not plots:
            return ["  None"]
        lines = [f"{'ID':<6} {'Site':<6} {'Size (m2)':>9}  {'Location':<18} {'Status':<9} Holder"]
        lines += [str(plot) for plot in plots]
        return lines

    # ------------------------------------------------------------------
    # 1. Overall summary
    # ------------------------------------------------------------------

    def overall_summary(self):
        system = self.system
        plots = system.list_plots()
        occupied = len([plot for plot in plots if not plot.is_vacant()])
        charges = system.list_charges()

        lines = [
            "GREENROOTS - OVERALL SUMMARY",
            LINE,
            f"Allotment sites:       {len(system.sites)}",
            f"Plots:                 {len(plots)}  (occupied {occupied}, vacant {len(plots) - occupied})",
            f"Plot holders:          {len(system.plot_holders)}",
            f"Allocations:           {len(system.allocations)}",
            f"Announcements:         {len(system.announcements)}",
            f"Charges issued:        {len(charges)}  (total {money(self._total_charged(charges))})",
            f"Payments received:     {len(system.payments)}  (total {money(self._total_paid(charges))})",
            f"Total outstanding:     {money(self._total_outstanding(charges))}",
            "",
            f"{'ID':<6} {'Site':<24} {'Plots':>5} {'Occupied':>9} {'Vacant':>7} {'Owed':>10}",
            LINE,
        ]
        for site in system.list_sites():
            owed = self._total_outstanding(system.list_charges_for_site(site.site_id))
            lines.append(f"{site.site_id:<6} {site.name:<24} {site.count_plots():>5} "
                         f"{site.count_occupied_plots():>9} {site.count_vacant_plots():>7} "
                         f"{money(owed):>10}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # 2. Summary for one site
    # ------------------------------------------------------------------

    def site_summary(self, site_id):
        system = self.system
        site = system.get_site(site_id)
        plots = list(site.plots.values())
        charges = system.list_charges_for_site(site.site_id)
        total_area = sum(plot.size for plot in plots)
        if plots:
            occupancy = f"{site.count_occupied_plots() / len(plots):.0%} occupied"
        else:
            occupancy = "no plots yet"

        lines = [
            f"SITE SUMMARY: {site.name} ({site.site_id})",
            LINE,
            f"Location:     {site.location}",
            f"Manager:      {site.manager}",
            f"Facilities:   {', '.join(sorted(site.facilities)) or '-'}",
            f"Plots:        {len(plots)} total, {site.count_occupied_plots()} occupied, "
            f"{site.count_vacant_plots()} vacant ({occupancy})",
            f"Total area:   {total_area:.1f} m2",
            f"Charges:      {money(self._total_charged(charges))} charged, "
            f"{money(self._total_paid(charges))} paid, "
            f"{money(self._total_outstanding(charges))} outstanding",
            "",
            "Plots:",
        ]
        lines += self._plot_table(plots)

        lines += ["", "Plot holders at this site:"]
        holder_ids = sorted({plot.holder_id for plot in plots if plot.holder_id})
        if not holder_ids:
            lines.append("  None")
        for holder_id in holder_ids:
            holder = system.get_plot_holder(holder_id)
            lines.append(f"  {holder.person_id}  {holder.name:<20} {holder.get_member_type():<14} "
                         f"{holder.phone}")

        lines += ["", "Latest announcements:"]
        announcements = system.list_announcements_for_site(site.site_id)
        if not announcements:
            lines.append("  None")
        for announcement in announcements[:3]:
            lines.append(f"  {announcement.publication_date}  {announcement.title} "
                         f"({announcement.announcement_type.value})")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # 3. Occupied and vacant plots
    # ------------------------------------------------------------------

    def plots_report(self):
        plots = self.system.list_plots()
        occupied = [plot for plot in plots if not plot.is_vacant()]
        vacant = [plot for plot in plots if plot.is_vacant()]
        lines = ["OCCUPIED AND VACANT PLOTS", LINE, f"Occupied plots ({len(occupied)}):"]
        lines += self._plot_table(occupied)
        lines += ["", f"Vacant plots ({len(vacant)}):"]
        lines += self._plot_table(vacant)
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # 4. Plot holders and their allocations
    # ------------------------------------------------------------------

    def plot_holders_report(self):
        system = self.system
        lines = ["PLOT HOLDERS AND ALLOCATIONS", LINE]
        holders = system.list_plot_holders()
        if not holders:
            lines.append("No plot holders.")
        for holder in holders:
            lines.append(str(holder))
            lines.append(f"       Address: {holder.address}")
            allocations = system.list_allocations_for_holder(holder.person_id)
            if not allocations:
                lines.append("       Plots:   none")
            for allocation in allocations:
                lines.append(f"       Plot:    {allocation.plot.plot_id} at {allocation.plot.site_id} "
                             f"({allocation.plot.size:.1f} m2) since {allocation.allocation_date}")
            lines.append("")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # 5. Charges and payment history
    # ------------------------------------------------------------------

    def charges_and_payments_report(self):
        system = self.system
        charges = system.list_charges()
        lines = [
            "MAINTENANCE CHARGES AND PAYMENT HISTORY",
            LINE,
            "Charges:",
            f"{'ID':<6} {'Year':<5} {'Holder':<6} {'Name':<18} {'Plot':<6} "
            f"{'Total':>8}  {'Paid':>8}  {'Owed':>8}  Status",
        ]
        lines += [str(charge) for charge in charges] or ["  None"]
        lines += [
            "",
            "Payments:",
            f"{'Ref':<8} {'Date':<11} {'Holder':<6} {'Charge':<6} {'Type':<18} "
            f"{'Method':<17} {'Amount':>9}",
        ]
        payments = sorted(system.list_payments(), key=lambda payment: payment.payment_date)
        lines += [str(payment) for payment in payments] or ["  None"]
        lines += [
            "",
            f"Total charged:      {money(self._total_charged(charges))}",
            f"Total paid:         {money(self._total_paid(charges))}",
            f"Total outstanding:  {money(self._total_outstanding(charges))}",
        ]
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # 6. Outstanding balances
    # ------------------------------------------------------------------

    def outstanding_balances_report(self):
        system = self.system
        rows = []
        for holder in system.list_plot_holders():
            balance = system.get_holder_balance(holder.person_id)
            if balance > 0:
                unpaid = [charge for charge in system.list_charges_for_holder(holder.person_id)
                          if not charge.is_paid()]
                rows.append((balance, holder, unpaid))
        rows.sort(key=lambda row: row[0], reverse=True)     # biggest debt first

        lines = ["OUTSTANDING BALANCES", LINE]
        if not rows:
            lines.append("Nobody owes any money.")
            return "\n".join(lines)
        lines.append(f"{'Holder':<7} {'Name':<20} {'Type':<14} {'Unpaid charges':<16} {'Owed':>10}")
        for balance, holder, unpaid in rows:
            charge_ids = ", ".join(charge.charge_id for charge in unpaid)
            lines.append(f"{holder.person_id:<7} {holder.name:<20} {holder.get_member_type():<14} "
                         f"{charge_ids:<16} {money(balance):>10}")
        total = round(sum(row[0] for row in rows), 2)
        lines += [LINE, f"Total outstanding: {money(total)}"]
        return "\n".join(lines)
