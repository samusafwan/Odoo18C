from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_invoice_pdf_custom(self):
        return self.env.ref("account.account_invoices").report_action(self)
