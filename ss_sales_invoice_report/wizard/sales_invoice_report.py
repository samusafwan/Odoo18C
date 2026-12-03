from odoo import _, fields, models
from odoo.exceptions import ValidationError


class SalesInvoiceReport(models.TransientModel):
    _name = "ss.sales.invoice.report"
    _description = "Sales Invoice Report"

    period = fields.Selection(
        [("today", "Today"), ("range", "Custom Date Range")],
        required=True,
        default="today",
    )
    date_from = fields.Date(string="From Date", default=fields.Date.context_today)
    date_to = fields.Date(string="To Date", default=fields.Date.context_today)

    def _get_date_range(self):
        self.ensure_one()
        if self.period == "today":
            date_from = date_to = fields.Date.context_today(self)
        else:
            date_from, date_to = self.date_from, self.date_to
            if not date_from or not date_to:
                raise ValidationError(_("Enter both From Date and To Date."))
            if date_from > date_to:
                raise ValidationError(_("From Date must be on or before To Date."))

        return date_from, date_to

    def _get_invoice_domain(self, date_from, date_to):
        return [
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("invoice_date", ">=", date_from),
            ("invoice_date", "<=", date_to),
        ]

    def action_print_report(self):
        self.ensure_one()
        self._get_date_range()
        return self.env.ref("ss_sales_invoice_report.action_print_sales_invoice_report").report_action(self)

    def action_view_report(self):
        date_from, date_to = self._get_date_range()
        list_view = self.env.ref("ss_sales_invoice_report.view_sales_invoice_report_list")
        return {
            "type": "ir.actions.act_window",
            "name": _("Sales Invoice Report"),
            "res_model": "account.move",
            "view_mode": "list",
            "views": [(list_view.id, "list")],
            "target": "current",
            "domain": self._get_invoice_domain(date_from, date_to),
            "context": dict(self.env.context, create=False, edit=False, delete=False),
        }
