from odoo import _, models


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_print_pdf(self):
        action = super().action_print_pdf()
        if (
            self.state != "posted"
            or not self.is_sale_document(include_receipts=True)
            or action.get("type") != "ir.actions.report"
            or action.get("report_type") != "qweb-pdf"
        ):
            return action

        return {
            "type": "ir.actions.client",
            "tag": "odoo18_invoice_direct_print.preview",
            "name": _("Print Invoice"),
            "target": "new",
            "params": {
                "path": "/report/pdf/%s/%s" % (action["report_name"], self.id),
                "report_context": action.get("context") or {},
            },
        }
