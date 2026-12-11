"""Run without Odoo: python sales_core/tests/check_last_price_policy.py"""
import importlib.util
from datetime import date
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    'last_price_policy', Path(__file__).parents[1] / 'last_price_policy.py',
)
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


def invoice_line(identifier, customer=10, day=1, price=15, **overrides):
    row = {
        'id': identifier, 'company_id': 1, 'product_id': 1,
        'move_id.move_type': 'out_invoice', 'move_id.state': 'posted',
        'invoice_date': date(2026, 1, day), 'display_type': 'product',
        'sc_adjustment_kind': False, 'is_downpayment': False,
        'quantity': 1, 'price_unit': price, 'product_uom_id.category_id': 1,
        'move_id.commercial_partner_id': customer,
    }
    return {**row, **overrides}


class VisibleInvoiceLines:
    """Model double: tests the actual policy using filtered, visible candidate rows."""
    def __init__(self, rows, visible_ids=None):
        self.rows = rows
        self.visible_ids = visible_ids
        self.calls = []

    def search(self, domain, *, order, limit):
        self.calls.append(domain)
        assert order == 'invoice_date desc, id desc'
        assert limit == 1
        operators = {
            '=': lambda a, b: a == b, '<=': lambda a, b: a <= b,
            '>': lambda a, b: a > b, '>=': lambda a, b: a >= b,
        }
        rows = [row for row in self.rows
                if (self.visible_ids is None or row['id'] in self.visible_ids)
                and all(operators[operator](row[field], value) for field, operator, value in domain)]
        rows.sort(key=lambda row: (row['invoice_date'], row['id']), reverse=True)
        return rows[0] if rows else False


class LastPricePolicyTests(unittest.TestCase):
    def lookup(self, model, customer=10):
        return policy.find_last_invoice_line(
            model, product_id=1, commercial_partner_id=customer, company_id=1,
            uom_category_id=1, date=date(2026, 1, 10),
        )

    def test_customer_history_wins_over_newer_other_customer_invoice(self):
        model = VisibleInvoiceLines([
            invoice_line(1, day=1, price=12), invoice_line(2, day=3, price=15),
            invoice_line(3, customer=20, day=8, price=19),
        ])
        self.assertEqual(self.lookup(model)['price_unit'], 15)
        self.assertEqual(len(model.calls), 1)

    def test_fallback_uses_latest_visible_item_invoice(self):
        model = VisibleInvoiceLines([
            invoice_line(1, customer=20, day=1), invoice_line(2, customer=30, day=3, price=19),
        ])
        self.assertEqual(self.lookup(model)['price_unit'], 19)
        self.assertEqual(len(model.calls), 2)

    def test_no_history_returns_false(self):
        self.assertFalse(self.lookup(VisibleInvoiceLines([])))

    def test_zero_price_is_valid_history(self):
        model = VisibleInvoiceLines([invoice_line(1, price=0)])
        self.assertEqual(self.lookup(model)['price_unit'], 0)
        self.assertEqual(len(model.calls), 1)

    def test_invalid_sources_do_not_replace_real_customer_price(self):
        rows = [invoice_line(1, day=1, price=12)]
        invalid = [
            {'company_id': 2}, {'product_id': 2}, {'move_id.move_type': 'out_refund'},
            {'move_id.state': 'draft'}, {'move_id.state': 'cancel'}, {'day': 20},
            {'display_type': 'line_note'}, {'sc_adjustment_kind': 'roundoff'},
            {'is_downpayment': True}, {'quantity': 0}, {'quantity': -1},
            {'price': -1}, {'product_uom_id.category_id': 2},
        ]
        rows.extend(invoice_line(index + 2, day=9, **values)
                    if 'day' not in values else invoice_line(index + 2, **values)
                    for index, values in enumerate(invalid))
        self.assertEqual(self.lookup(VisibleInvoiceLines(rows))['id'], 1)

    def test_record_visibility_is_preserved(self):
        model = VisibleInvoiceLines([
            invoice_line(1, customer=20, price=13), invoice_line(2, day=8, price=99),
        ], visible_ids={1})
        self.assertEqual(self.lookup(model)['price_unit'], 13)

    def test_same_day_tie_uses_latest_invoice_line(self):
        model = VisibleInvoiceLines([invoice_line(1, price=15), invoice_line(2, price=17)])
        self.assertEqual(self.lookup(model)['price_unit'], 17)


if __name__ == '__main__':
    unittest.main(verbosity=2)
