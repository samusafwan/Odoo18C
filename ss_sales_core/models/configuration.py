from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    ss_auto_last_invoice_price = fields.Boolean(string='Auto Last Invoice Price')


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    ss_auto_last_invoice_price = fields.Boolean(
        related='company_id.ss_auto_last_invoice_price', readonly=False,
    )


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    ss_exclude_price_history = fields.Boolean(
        string='Exclude from Sales Price History',
        help='Enable for custom discount, rounding and other adjustment products. '
             'Standard Odoo discount products and down payments are excluded automatically.',
    )
