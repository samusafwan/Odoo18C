"""Invoice selection policy, independent of the Odoo runtime."""


def find_last_invoice_line(lines, *, product_id, commercial_partner_id, company_id,
                           uom_category_id, date):
    # ``lines`` is the caller's normal ORM model, never an elevated recordset.
    domain = [
        ('company_id', '=', company_id),
        ('product_id', '=', product_id),
        ('move_id.move_type', '=', 'out_invoice'),
        ('move_id.state', '=', 'posted'),
        ('invoice_date', '<=', date),
        ('display_type', '=', 'product'),
        ('sc_adjustment_kind', '=', False),
        ('is_downpayment', '=', False),
        ('quantity', '>', 0),
        ('price_unit', '>=', 0),
        ('product_uom_id.category_id', '=', uom_category_id),
    ]
    order = 'invoice_date desc, id desc'
    source = lines.search(domain + [
        ('move_id.commercial_partner_id', '=', commercial_partner_id),
    ], order=order, limit=1)
    return source or lines.search(domain, order=order, limit=1)
