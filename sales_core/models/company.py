from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    sc_rounding_account_id = fields.Many2one(
        'account.account', string='Manual Round-off Account', check_company=True,
        domain="[('account_type', 'in', ['income', 'income_other', 'expense', 'expense_direct_cost'])]",
        help='Account used by tax-free manual round-off lines. Set separately for each company.',
    )
