from odoo import _, fields, models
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


def history_action(line):
    line.ensure_one()
    if not line.product_id:
        raise UserError(_('Select and save an item first.'))
    action = line.env['ir.actions.actions']._for_xml_id('sales_core.action_price_history')
    action['domain'] = [
        ('product_id', '=', line.product_id.id),
        ('move_id.move_type', 'in', ['out_invoice', 'out_refund']),
        ('move_id.state', '=', 'posted'),
        ('display_type', '=', 'product'),
        ('sc_adjustment_kind', '=', False),
    ]
    action['context'] = {'create': False, 'edit': False, 'delete': False}
    action['name'] = _('Invoice Prices: %s', line.product_id.display_name)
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

    def action_sc_price_history(self):
        return history_action(self)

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

    def action_sc_price_history(self):
        return history_action(self)
