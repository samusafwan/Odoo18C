from odoo import api, fields, models


def _company_price_default(model):
    company = model.env['res.company'].browse(
        model.env.context.get('default_company_id') or model.env.company.id
    )
    return company.ss_auto_last_invoice_price


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    ss_auto_last_invoice_price = fields.Boolean(
        string='Auto Last Invoice Price', copy=False,
        default=_company_price_default,
        help='Use invoice history only when selecting a product. Existing lines are not repriced.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'ss_auto_last_invoice_price' not in vals and vals.get('company_id'):
                vals['ss_auto_last_invoice_price'] = self.env['res.company'].browse(vals['company_id']).ss_auto_last_invoice_price
        return super().create(vals_list)

    @api.onchange('company_id')
    def _onchange_ss_price_company(self):
        if not self._origin.id and not self.order_line:
            self.ss_auto_last_invoice_price = self.company_id.ss_auto_last_invoice_price


class AccountMove(models.Model):
    _inherit = 'account.move'

    ss_auto_last_invoice_price = fields.Boolean(
        string='Auto Last Invoice Price', copy=False,
        default=_company_price_default,
        help='Use invoice history for newly selected products on customer invoices.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'ss_auto_last_invoice_price' not in vals and vals.get('company_id'):
                vals['ss_auto_last_invoice_price'] = self.env['res.company'].browse(vals['company_id']).ss_auto_last_invoice_price
        return super().create(vals_list)

    @api.onchange('company_id')
    def _onchange_ss_price_company(self):
        if not self._origin.id and not self.invoice_line_ids:
            self.ss_auto_last_invoice_price = self.company_id.ss_auto_last_invoice_price


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    ss_history_button = fields.Boolean(store=False)
    ss_priced_product_id = fields.Many2one('product.product', copy=False)

    def init(self):
        super().init()
        # Initialize selection tracking for pre-installation lines without
        # changing any document price, or opting existing documents in.
        self.env.cr.execute('''UPDATE sale_order_line
            SET ss_priced_product_id = product_id
            WHERE ss_priced_product_id IS NULL AND product_id IS NOT NULL''')

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        for line in lines:
            line.ss_priced_product_id = line.product_id
        return lines

    @api.depends('product_id', 'product_uom', 'product_uom_qty')
    def _compute_price_unit(self):
        normal = self.env['sale.order.line']
        candidates = self.env['sale.order.line']
        for line in self:
            enabled = line.order_id.ss_auto_last_invoice_price
            same_product = line.product_id and (
                line.ss_priced_product_id == line.product_id
            )
            if enabled and same_product:
                # Keep the cached/stored price, including a manual override.
                continue
            normal |= line
            if enabled and line.product_id and not line.display_type and not line.is_downpayment:
                candidates |= line
        super(SaleOrderLine, normal)._compute_price_unit()
        for line in normal:
            line.ss_priced_product_id = line.product_id
        candidates._ss_apply_last_invoice_price()

    @api.onchange('product_id')
    def _onchange_product_id(self):
        result = super()._onchange_product_id()
        # Odoo resets prices here after stored price computations have run.
        # Apply history last for a product selection, including unsaved lines.
        self._ss_apply_last_invoice_price()
        return result

    def _ss_apply_last_invoice_price(self):
        for line in self:
            if (not line.order_id.ss_auto_last_invoice_price or not line.product_id
                    or line.display_type or line.is_downpayment or line.qty_invoiced
                    or line.order_id.state not in ('draft', 'sent', 'sale')):
                continue
            price = self.env['ss.sales.price.history']._last_price(
                line.product_id, line.order_id.partner_id, line.company_id,
                line.currency_id, line.product_uom, line.tax_id,
                fields.Date.to_date(line.order_id.date_order) or fields.Date.context_today(line),
            )
            if price is not None:
                line.price_unit = price
                line.technical_price_unit = price
            line.ss_priced_product_id = line.product_id


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    ss_history_button = fields.Boolean(store=False)
    ss_priced_product_id = fields.Many2one('product.product', copy=False)

    def init(self):
        super().init()
        self.env.cr.execute('''UPDATE account_move_line
            SET ss_priced_product_id = product_id
            WHERE ss_priced_product_id IS NULL AND product_id IS NOT NULL''')

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        for line in lines:
            line.ss_priced_product_id = line.product_id
        return lines

    @api.depends('product_id', 'product_uom_id')
    def _compute_price_unit(self):
        normal = self.env['account.move.line']
        candidates = self.env['account.move.line']
        for line in self:
            enabled = line.move_id.ss_auto_last_invoice_price and line.move_id.move_type == 'out_invoice'
            same_product = line.product_id and (
                line.ss_priced_product_id == line.product_id
            )
            if enabled and (same_product or line.sale_line_ids):
                continue
            normal |= line
            if enabled and line.product_id and line.display_type == 'product' and not line.is_downpayment:
                candidates |= line
        super(AccountMoveLine, normal)._compute_price_unit()
        for line in normal:
            line.ss_priced_product_id = line.product_id
        for line in candidates:
            if line.move_id.state != 'draft':
                continue
            price = self.env['ss.sales.price.history']._last_price(
                line.product_id, line.move_id.partner_id, line.company_id,
                line.currency_id, line.product_uom_id, line.tax_ids,
                line.move_id.invoice_date or fields.Date.context_today(line),
            )
            if price is not None:
                line.price_unit = price
            line.ss_priced_product_id = line.product_id
