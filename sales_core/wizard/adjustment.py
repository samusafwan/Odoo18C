from collections import defaultdict
from math import isclose, isfinite

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class SalesCoreAdjustment(models.TransientModel):
    _name = 'sales.core.adjustment'
    _description = 'Sales Core Document Adjustment'
    _check_company_auto = True

    sale_order_id = fields.Many2one('sale.order', check_company=True)
    move_id = fields.Many2one('account.move', check_company=True)
    company_id = fields.Many2one('res.company', compute='_compute_document')
    currency_id = fields.Many2one('res.currency', compute='_compute_document')
    kind = fields.Selection([('discount', 'Discount'), ('roundoff', 'Manual Round-off')], required=True)
    discount_type = fields.Selection([
        ('percent', 'Global Discount (%)'), ('fixed', 'Fixed Amount'),
    ], default='percent', required=True)
    percentage = fields.Float(string='Discount (%)', digits=(16, 4))
    amount = fields.Monetary(string='Amount', help='Positive amount in document currency. Fixed discount includes tax.')
    direction = fields.Selection([('deduct', 'Deduct'), ('add', 'Add')], default='deduct', required=True)

    @api.depends('sale_order_id', 'move_id')
    def _compute_document(self):
        for wizard in self:
            document = wizard.sale_order_id or wizard.move_id
            wizard.company_id = document.company_id
            wizard.currency_id = document.currency_id

    @api.constrains('sale_order_id', 'move_id')
    def _check_target(self):
        for wizard in self:
            if bool(wizard.sale_order_id) == bool(wizard.move_id):
                raise ValidationError(_('Choose exactly one sales order or invoice.'))

    def _document(self):
        self.ensure_one()
        self._check_target()
        document = self.sale_order_id or self.move_id
        document.check_access('write')
        if document.company_id not in self.env.companies:
            raise UserError(_('Switch to the document company first.'))
        if self.sale_order_id:
            if document.state not in ('draft', 'sent', 'sale') or document.locked:
                raise UserError(_('Unlock the quotation/order before applying adjustments.'))
            if document.order_line.invoice_lines:
                raise UserError(_('This order has invoice lines. Make further adjustments on its draft invoice.'))
        elif document.state != 'draft' or document.move_type != 'out_invoice':
            raise UserError(_('Adjustments are available on draft customer invoices only.'))
        if self.move_id and document.invoice_cash_rounding_id:
            raise UserError(_('Remove automatic cash rounding before using Sales Core adjustments.'))
        return document

    def _lines(self, document):
        return document.order_line if self.sale_order_id else document.invoice_line_ids

    def _taxes(self, line):
        return line.tax_id if self.sale_order_id else line.tax_ids

    def _product_account(self, product, document):
        product = product.with_company(document.company_id)
        account = product.property_account_income_id or product.categ_id.property_account_income_categ_id
        if not account:
            raise UserError(_('Configure an income account on the Global Discount product or its category.'))
        return document.fiscal_position_id.map_account(account) if document.fiscal_position_id else account

    def _create_line(self, document, product, price, taxes, name, kind):
        vals = {
            'product_id': product.id, 'name': name, 'price_unit': price,
            'discount': 0, 'sequence': 9998 if kind == 'discount' else 9999,
            'sc_adjustment_kind': kind,
        }
        if self.sale_order_id:
            vals.update(order_id=document.id, product_uom_qty=1,
                        product_uom=product.uom_id.id, tax_id=[fields.Command.set(taxes.ids)])
            return self.env['sale.order.line'].create(vals)
        account = (document.company_id.sc_rounding_account_id if kind == 'roundoff'
                   else self._product_account(product, document))
        vals.update(move_id=document.id, quantity=1, product_uom_id=product.uom_id.id,
                    account_id=account.id, tax_ids=[fields.Command.set(taxes.ids)])
        return self.env['account.move.line'].create(vals)

    def _discount_groups(self, document):
        groups = defaultdict(float)
        for line in self._lines(document):
            if line.sc_adjustment_kind or (line.display_type and line.display_type != 'product'):
                continue
            if self.sale_order_id and line.is_downpayment:
                continue
            taxes = self._taxes(line)
            if any(t.amount_type not in ('percent', 'division')
                   for t in taxes.flatten_taxes_hierarchy()):
                raise UserError(_('Global discounts support percentage/division taxes only; fixed or custom taxes need a separate discount calculation.'))
            quantity = line.product_uom_qty if self.sale_order_id else line.quantity
            raw = line.price_unit * quantity * (1 - line.discount / 100)
            if raw < 0:
                raise UserError(_('Global discounts require non-negative item amounts. Remove existing manual discount/return lines first.'))
            # Keep separate tax sets, including price-included and compound taxes.
            groups[tuple(sorted(taxes.ids))] += raw
        return groups

    def action_apply(self):
        document = self._document()
        self = self.with_company(document.company_id)
        if not isfinite(self.amount) or not isfinite(self.percentage):
            raise ValidationError(_('Enter finite numeric values.'))
        if self.kind == 'roundoff':
            return self._apply_roundoff(document)
        if self.discount_type == 'percent' and not 0 <= self.percentage <= 100:
            raise ValidationError(_('Discount percentage must be between 0 and 100.'))
        if self.amount < 0:
            raise ValidationError(_('Enter a positive amount.'))
        groups = self._discount_groups(document)
        Tax = self.env['account.tax']
        total = sum(Tax.browse(ids).compute_all(
            value, currency=document.currency_id, quantity=1,
            partner=document.partner_id,
        )['total_included'] for ids, value in groups.items())
        if document.currency_id.is_zero(total):
            raise UserError(_('Add invoiceable items before applying a discount.'))
        if self.discount_type == 'fixed' and self.amount > total:
            raise ValidationError(_('The fixed discount cannot exceed the item total including tax.'))
        ratio = self.percentage / 100 if self.discount_type == 'percent' else self.amount / total
        old = self._lines(document).filtered(lambda line: line.sc_adjustment_kind == 'discount')
        # Existing order adjustments already invoiced were rejected above.
        old.unlink()
        if not ratio:
            return {'type': 'ir.actions.act_window_close'}
        product = self.env.ref('sales_core.product_discount')
        before = document.amount_total
        for ids, raw in groups.items():
            if raw:
                label = (_('Global Discount (%s%%)', self.percentage)
                         if self.discount_type == 'percent' else _('Fixed Amount Discount'))
                self._create_line(document, product, -raw * ratio, Tax.browse(ids), label, 'discount')
        if document.currency_id.compare_amounts(document.amount_total, 0) < 0:
            raise ValidationError(_('The discount and existing round-off cannot make the total negative.'))
        # Tax-group rounding can differ by a minor unit. Never silently change a fixed discount.
        if self.discount_type == 'fixed' and document.currency_id.compare_amounts(
                before - document.amount_total, self.amount):
            raise UserError(_('This fixed discount cannot be represented exactly with the current tax rounding. Adjust the amount by a currency minor unit or use a percentage discount.'))
        return {'type': 'ir.actions.act_window_close'}

    def _apply_roundoff(self, document):
        if self.amount < 0:
            raise ValidationError(_('Enter a positive round-off amount and choose Add or Deduct.'))
        currency = document.currency_id
        if not isclose(self.amount, currency.round(self.amount), rel_tol=0, abs_tol=1e-9):
            raise ValidationError(_('Round-off must match the currency decimal precision.'))
        if self.amount and not document.company_id.sc_rounding_account_id:
            raise UserError(_('Configure Settings > Users & Companies > Companies > Sales Core > Manual Round-off Account.'))
        old = self._lines(document).filtered(lambda line: line.sc_adjustment_kind == 'roundoff')
        old.unlink()
        if not self.amount:
            return {'type': 'ir.actions.act_window_close'}
        signed = self.amount if self.direction == 'add' else -self.amount
        if currency.compare_amounts(document.amount_total + signed, 0) < 0:
            raise ValidationError(_('Round-off cannot make the document total negative.'))
        self._create_line(document, self.env.ref('sales_core.product_roundoff'), signed,
                          self.env['account.tax'], _('Manual Round-off'), 'roundoff')
        return {'type': 'ir.actions.act_window_close'}
