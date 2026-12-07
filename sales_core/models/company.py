from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    sc_auto_last_price = fields.Boolean(
        string='Auto Last Invoice Price by Default',
        help='Enable last invoice unit-price filling on new quotations, orders and customer invoices. '
             'The customer history is preferred; otherwise the latest company invoice is used. '
             'Discount percentages are not copied.',
    )

    sc_rounding_account_id = fields.Many2one(
        'account.account', string='Manual Round-off Account', check_company=True,
        domain="[('account_type', 'in', ['income', 'income_other', 'expense', 'expense_direct_cost'])]",
        help='Account used by tax-free manual round-off lines. Set separately for each company.',
    )
