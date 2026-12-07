from odoo import api, fields, models

from ..last_price_policy import find_last_invoice_line


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    sc_auto_last_price = fields.Boolean(
        string='Auto Last Invoice Price', compute='_compute_sc_auto_last_price',
        store=True, readonly=False, precompute=True, copy=True,
        help='When selecting an item, use this customer\'s latest posted invoice unit price; '
             'otherwise use the latest posted company invoice price for the item. '
             'Select the customer and enable this option before adding items. '
             'Existing manual prices and discounts are kept.',
    )

    @api.depends('company_id')
    def _compute_sc_auto_last_price(self):
        for order in self:
            order.sc_auto_last_price = order.company_id.sc_auto_last_price

    def _prepare_invoice(self):
        values = super()._prepare_invoice()
        values['sc_auto_last_price'] = self.sc_auto_last_price
        return values


class AccountMove(models.Model):
    _inherit = 'account.move'

    sc_auto_last_price = fields.Boolean(
        string='Auto Last Invoice Price', compute='_compute_sc_auto_last_price',
        store=True, readonly=False, precompute=True, copy=True,
        help='Fill the unit price when selecting items on draft customer invoices. '
             'Prefer this customer\'s history, then the latest company invoice. '
             'Discount percentages are not copied. Existing sales-order prices are kept.',
    )

    @api.depends('company_id')
    def _compute_sc_auto_last_price(self):
        for move in self:
            move.sc_auto_last_price = move.company_id.sc_auto_last_price


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    @api.model
    def _sc_last_invoice_price(self, product, partner, company, currency, uom, date, taxes):
        """Return a comparable *unit* price, or None; never elevate invoice access."""
        if not (product and partner and company and currency and uom):
            return None
        lines = self.env['account.move.line']
        if not lines.has_access('read'):
            return None
        date = fields.Date.to_date(date) or fields.Date.context_today(self)
        source = find_last_invoice_line(
            lines.with_company(company), product_id=product.id,
            commercial_partner_id=partner.commercial_partner_id.id,
            company_id=company.id, uom_category_id=uom.category_id.id, date=date,
        )
        if not source:
            return None

        # A zero-price sale is valid history. Never use truthiness for a found price.
        price = source.price_unit
        if source.tax_ids == taxes and source.product_uom_id == uom and source.currency_id == currency:
            return price
        # Normalize taxes before converting, including fixed taxes across units/currencies.
        details = source.tax_ids._get_tax_details(
            price, 1.0, rounding_method='round_globally',
            product=product, product_uom=source.product_uom_id,
        )
        price = details['total_excluded']
        price = source.product_uom_id._compute_price(price, uom)
        price = source.currency_id._convert(price, currency, company, date, round=False)
        # Rebuild the target's price-included taxes at full unit-price precision.
        details = taxes.with_company(company)._get_tax_details(
            price, 1.0, rounding_method='round_globally',
            product=product, product_uom=uom, special_mode='total_excluded',
        )
        price += sum(item['tax_amount'] for item in details['taxes_data'] if item['tax'].price_include)
        return price

    @api.depends('product_id', 'product_uom_id')
    def _compute_price_unit(self):
        super()._compute_price_unit()
        if self.env.context.get('sales_core_skip_last_price'):
            return
        for line in self:
            move = line.move_id
            if (not move.sc_auto_last_price or move.state != 'draft'
                    or move.move_type != 'out_invoice' or line.display_type != 'product'
                    or line.is_imported or line.sc_adjustment_kind or line.is_downpayment
                    or line.sale_line_ids):
                continue
            price = self._sc_last_invoice_price(
                line.product_id, move.partner_id, move.company_id,
                move.currency_id, line.product_uom_id,
                move.invoice_date or move.date, line._get_computed_taxes(),
            )
            if price is not None:
                line.price_unit = price


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _reset_price_unit(self):
        # Odoo calls this only when it is allowed to replace the unit price. Its
        # standard price_unit/technical_price_unit check protects manual edits.
        super()._reset_price_unit()
        self.ensure_one()
        order = self.order_id
        if (not order.sc_auto_last_price or self.env.context.get('sales_core_skip_last_price')
                or self.display_type or self.sc_adjustment_kind or self.is_downpayment
                or self.product_type == 'combo' or self.combo_item_id):
            return
        price = self.env['account.move.line']._sc_last_invoice_price(
            self.product_id, order.partner_id, order.company_id,
            order.currency_id, self.product_uom, order.date_order, self.tax_id,
        )
        if price is not None:
            self.update({'price_unit': price, 'technical_price_unit': price})
