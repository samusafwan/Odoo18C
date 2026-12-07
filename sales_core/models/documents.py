from odoo import _, api, fields, models
from odoo.exceptions import UserError


KINDS = [('discount', 'Global Discount'), ('roundoff', 'Manual Round-off')]


def adjustment_action(record, kind):
    record.ensure_one()
    is_sale = record._name == 'sale.order'
    return {
        'type': 'ir.actions.act_window',
        'name': _('Discount') if kind == 'discount' else _('Manual Round-off'),
        'res_model': 'sales.core.adjustment',
        'view_mode': 'form', 'target': 'new',
        'context': {
            'default_sale_order_id' if is_sale else 'default_move_id': record.id,
            'default_kind': kind,
        },
    }


def history_action(product):
    if not product:
        raise UserError(_('Select an item first.'))
    product.ensure_one()
    product.check_access('read')
    product.env['account.move.line'].check_access('read')
    action = product.env['ir.actions.actions']._for_xml_id('sales_core.action_price_history')
    action['domain'] = [
        ('product_id', '=', product.id),
        ('move_id.move_type', 'in', ['out_invoice', 'out_refund']),
        ('move_id.state', '=', 'posted'),
        ('display_type', '=', 'product'),
        ('sc_adjustment_kind', '=', False),
        ('company_id', 'in', product.env.companies.ids),
    ]
    action['context'] = {
        'allowed_company_ids': product.env.companies.ids,
        'create': False, 'edit': False, 'delete': False,
    }
    action['views'] = [(product.env.ref('sales_core.view_price_history_list').id, 'list')]
    action['view_mode'] = 'list'
    action['name'] = _('Invoice Prices: %s', product.display_name)
    # A dialog keeps the unsaved parent document mounted and editable.
    action['target'] = 'new'
    return action


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_sc_discount(self):
        return adjustment_action(self, 'discount')

    def action_sc_roundoff(self):
        return adjustment_action(self, 'roundoff')


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    sc_adjustment_kind = fields.Selection(KINDS, copy=True, index=True)
    sc_price_history = fields.Boolean(string='Price History', compute='_compute_sc_price_history')

    @api.depends('product_id')
    def _compute_sc_price_history(self):
        for line in self:
            line.sc_price_history = bool(line.product_id)

    def action_sc_price_history(self):
        self.ensure_one()
        return history_action(self.product_id)

    def _check_line_unlink(self):
        # Allow replacing our adjustments on confirmed, uninvoiced orders only.
        return super()._check_line_unlink().filtered(
            lambda line: not line.sc_adjustment_kind or line.invoice_lines
        )

    def _prepare_invoice_line(self, **optional_values):
        vals = super()._prepare_invoice_line(**optional_values)
        vals['sc_adjustment_kind'] = self.sc_adjustment_kind
        if self.sc_adjustment_kind == 'roundoff':
            account = self.company_id.sc_rounding_account_id
            if not account:
                raise UserError(_('Configure the company Manual Round-off Account first.'))
            vals['account_id'] = account.id
            vals['tax_ids'] = [fields.Command.clear()]
        return vals


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_sc_discount(self):
        return adjustment_action(self, 'discount')

    def action_sc_roundoff(self):
        return adjustment_action(self, 'roundoff')


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    sc_adjustment_kind = fields.Selection(KINDS, copy=True, index=True)
    sc_price_history = fields.Boolean(string='Price History', compute='_compute_sc_price_history')

    @api.depends('product_id')
    def _compute_sc_price_history(self):
        for line in self:
            line.sc_price_history = bool(line.product_id)

    @api.model
    def sc_get_price_history_action(self, product_id):
        # Product ID comes from the browser's current row; no line/order ID is needed.
        if type(product_id) is not int or product_id <= 0:
            raise UserError(_('Select an existing item first.'))
        return history_action(self.env['product.product'].browse(product_id).exists())

    def action_sc_price_history(self):
        self.ensure_one()
        return history_action(self.product_id)
