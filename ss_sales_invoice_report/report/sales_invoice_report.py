from collections import defaultdict

from odoo import api, models
from odoo.tools import format_date


class SalesInvoiceReportPDF(models.AbstractModel):
    _name = "report.ss_sales_invoice_report.sales_invoice_document"
    _description = "Sales Invoice Report PDF"

    @api.model
    def _get_report_values(self, docids, data=None):
        wizard = self.env["ss.sales.invoice.report"].browse(docids).exists()
        wizard.ensure_one()
        wizard.check_access("read")
        date_from, date_to = wizard._get_date_range()
        invoices = self.env["account.move"].search(
            wizard._get_invoice_domain(date_from, date_to),
            order="invoice_date desc, name desc, id desc",
        )
        invoice_groups = defaultdict(list)
        for invoice in invoices:
            invoice_groups[invoice.company_id, invoice.currency_id].append(invoice)

        sections = [
            {
                "company": company,
                "currency": currency,
                "invoices": moves,
                "subtotal": sum(move.amount_untaxed for move in moves),
                "vat": sum(move.amount_tax for move in moves),
                "total": sum(move.amount_total for move in moves),
            }
            for (company, currency), moves in invoice_groups.items()
        ]

        return {
            "doc_ids": wizard.ids,
            "doc_model": wizard._name,
            "docs": wizard,
            "date_from": format_date(self.env, date_from),
            "date_to": format_date(self.env, date_to),
            "sections": sections,
            "company": self.env.company,
        }
