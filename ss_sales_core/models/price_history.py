from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class PriceHistory(models.AbstractModel):
    _name = 'ss.sales.price.history'
    _description = 'Sales Invoice Price History'

    @api.model
    def _domain(self, product, company):
        # No sudo: both invoice-line ACLs and record rules apply to every query.
        if company.id not in self.env.companies.ids:
            raise AccessError(_('This company is not enabled for your session.'))
        domain = [
            ('company_id', '=', company.id), ('product_id', '=', product.id),
            ('parent_state', '=', 'posted'), ('move_id.move_type', '=', 'out_invoice'),
            ('invoice_date', '!=', False), ('display_type', '=', 'product'),
            ('quantity', '>', 0), ('is_downpayment', '=', False),
            ('sale_line_ids', 'not any', [('is_downpayment', '=', True)]),
            ('product_id.product_tmpl_id.ss_exclude_price_history', '=', False),
        ]
        # sale_management's global/fixed discount product is company-specific.
        if 'sale_discount_product_id' in company._fields and company.sale_discount_product_id:
            domain.append(('product_id', '!=', company.sale_discount_product_id.id))
        return domain

    @api.model
    def get_history(self, product_id, company_id, customer='', date_from=False,
                    date_to=False, offset=0):
        product = self.env['product.product'].browse(int(product_id)).exists()
        company = self.env['res.company'].browse(int(company_id)).exists()
        if not product or not company:
            raise ValidationError(_('Select a product and company first.'))
        product.check_access('read')
        company.check_access('read')
        domain = self._domain(product, company)
        if customer:
            domain.append(('move_id.partner_id.display_name', 'ilike', str(customer)[:200]))
        if date_from:
            domain.append(('invoice_date', '>=', fields.Date.to_date(date_from)))
        if date_to:
            domain.append(('invoice_date', '<=', fields.Date.to_date(date_to)))
        lines = self.env['account.move.line'].search(
            domain, order='invoice_date desc, id desc', limit=81, offset=max(0, int(offset)),
        )
        rows = [{
            'id': line.id, 'invoice': line.move_id.name,
            'date': fields.Date.to_string(line.invoice_date),
            'customer': line.move_id.partner_id.display_name,
            'quantity': line.quantity, 'uom': line.product_uom_id.display_name,
            'currency': line.currency_id.name, 'unit_price': line.price_unit,
            'discount': line.discount, 'total': line.price_total,
        } for line in lines[:80]]
        return {'rows': rows, 'has_more': len(lines) > 80}

    @api.model
    def _last_price(self, product, partner, company, currency, uom, taxes, date):
        if not product or not company or not currency or not uom:
            return None
        try:
            domain = self._domain(product, company)
            Line = self.env['account.move.line']
            customer_domain = [('move_id.commercial_partner_id', '=', partner.commercial_partner_id.id)] if partner else []
            source = Line.search(domain + customer_domain, order='invoice_date desc, id desc', limit=1) if partner else Line.browse()
            if not source:
                source = Line.search(domain, order='invoice_date desc, id desc', limit=1)
            if not source or source.product_uom_id.category_id != uom.category_id:
                return None
            # Strip included historical tax from the undiscounted unit price.
            # Never derive a unit price from subtotal or copy source.discount.
            net = source.tax_ids.with_company(company).with_context(round_base=False).compute_all(
                source.price_unit, currency=source.currency_id, quantity=1.0,
                product=product, partner=source.partner_id, rounding_method='round_globally',
            )['total_excluded']
            net = source.product_uom_id._compute_price(net, uom)
            net = source.currency_id._convert(net, currency, company, date, round=False)
            # Compute all target taxes on a net base, then add only included ones.
            # This also handles included fixed taxes and mixed included/excluded taxes.
            tax_result = taxes.with_company(company).with_context(round_base=False).compute_all(
                net, currency=currency, quantity=1.0, product=product,
                partner=partner, handle_price_include=False, rounding_method='round_globally',
            )
            included_ids = taxes.flatten_taxes_hierarchy().filtered('price_include').ids
            return net + sum(t['amount'] for t in tax_result['taxes'] if t['id'] in included_ids)
        except AccessError:
            # A salesperson without accounting access retains normal Odoo pricing.
            return None
