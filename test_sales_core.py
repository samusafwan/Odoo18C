from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestSalesCore(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data['company']
        cls.company.sc_rounding_account_id = cls.company_data['default_account_revenue']
        cls.env.ref('sales_core.product_discount').with_company(cls.company).property_account_income_id = cls.company_data['default_account_revenue']
        cls.tax15 = cls.env['account.tax'].create({
            'name': 'Sales Core 15%', 'amount': 15, 'amount_type': 'percent',
            'type_tax_use': 'sale', 'company_id': cls.company.id,
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Sales Core Test Item', 'type': 'service', 'invoice_policy': 'order',
            'property_account_income_id': cls.company_data['default_account_revenue'].id,
        })

    def invoice(self, price=100, taxes=None):
        return self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': self.partner_a.id,
            'company_id': self.company.id, 'journal_id': self.company_data['default_journal_sale'].id,
            'invoice_line_ids': [Command.create({
                'product_id': self.product.id, 'quantity': 1, 'price_unit': price,
                'account_id': self.company_data['default_account_revenue'].id,
                'tax_ids': [Command.set((taxes if taxes is not None else self.tax15).ids)],
            })],
        })

    def adjust(self, document, kind='discount', **values):
        target = 'sale_order_id' if document._name == 'sale.order' else 'move_id'
        self.env['sales.core.adjustment'].create({
            target: document.id, 'kind': kind, **values,
        }).action_apply()

    def test_percentage_and_replace(self):
        move = self.invoice()
        self.adjust(move, percentage=10)
        self.assertAlmostEqual(move.amount_total, 103.50)
        self.assertAlmostEqual(move.amount_tax, 13.50)
        self.adjust(move, percentage=20)
        self.assertAlmostEqual(move.amount_total, 92)
        self.assertEqual(len(move.invoice_line_ids.filtered('sc_adjustment_kind')), 1)
        self.adjust(move, percentage=0)
        self.assertAlmostEqual(move.amount_total, 115)

    def test_fixed_discount_includes_vat(self):
        move = self.invoice()
        self.adjust(move, discount_type='fixed', amount=11.50)
        self.assertAlmostEqual(move.amount_total, 103.50)

    def test_price_included_tax(self):
        included = self.tax15.copy({'name': 'Included 15%', 'price_include_override': 'tax_included'})
        move = self.invoice(price=115, taxes=included)
        self.assertAlmostEqual(move.amount_total, 115)
        self.adjust(move, discount_type='fixed', amount=11.50)
        self.assertAlmostEqual(move.amount_total, 103.50)

    def test_mixed_tax_discount(self):
        move = self.invoice()
        move.write({'invoice_line_ids': [Command.create({
            'product_id': self.product.id, 'quantity': 1, 'price_unit': 100,
            'account_id': self.company_data['default_account_revenue'].id,
            'tax_ids': [Command.clear()],
        })]})
        self.adjust(move, percentage=10)
        self.assertAlmostEqual(move.amount_total, 193.50)
        self.assertEqual(len(move.invoice_line_ids.filtered('sc_adjustment_kind')), 2)

    def test_manual_roundoff_and_replace(self):
        move = self.invoice(price=55)
        self.assertAlmostEqual(move.amount_total, 63.25)
        tax = move.amount_tax
        self.adjust(move, kind='roundoff', amount=.25, direction='deduct')
        self.assertAlmostEqual(move.amount_total, 63)
        self.assertAlmostEqual(move.amount_tax, tax)
        self.adjust(move, kind='roundoff', amount=.75, direction='add')
        self.assertAlmostEqual(move.amount_total, 64)
        self.assertAlmostEqual(move.amount_tax, tax)
        rounding = move.invoice_line_ids.filtered(lambda line: line.sc_adjustment_kind == 'roundoff')
        self.assertEqual(len(rounding), 1)
        self.assertFalse(rounding.tax_ids)
        self.assertEqual(rounding.account_id, self.company.sc_rounding_account_id)
        self.adjust(move, kind='roundoff', amount=0)
        self.assertAlmostEqual(move.amount_total, 63.25)

    def test_invalid_inputs(self):
        move = self.invoice()
        for values in ({'percentage': 101}, {'discount_type': 'fixed', 'amount': 116},
                       {'kind': 'roundoff', 'amount': .251}, {'kind': 'roundoff', 'amount': -1}):
            with self.assertRaises(ValidationError), self.cr.savepoint():
                self.adjust(move, **values)

    def test_posted_invoice_rejected(self):
        move = self.invoice()
        move.action_post()
        with self.assertRaises(UserError), self.cr.savepoint():
            self.adjust(move, percentage=10)

    def test_sale_to_invoice(self):
        order = self.env['sale.order'].create({
            'partner_id': self.partner_a.id, 'company_id': self.company.id,
            'order_line': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 1,
                'price_unit': 55, 'tax_id': [Command.set(self.tax15.ids)],
            })],
        })
        self.adjust(order, kind='roundoff', amount=.25)
        self.assertAlmostEqual(order.amount_total, 63)
        order.action_confirm()
        order.action_unlock()
        self.adjust(order, kind='roundoff', amount=.75, direction='add')
        self.assertAlmostEqual(order.amount_total, 64)
        self.adjust(order, percentage=20)
        self.assertAlmostEqual(order.amount_total, 51.35)
        invoices = order._create_invoices()
        self.assertEqual(len(invoices), 1)
        self.assertAlmostEqual(invoices.amount_total, order.amount_total)
        rounding = invoices.invoice_line_ids.filtered(lambda line: line.sc_adjustment_kind == 'roundoff')
        self.assertEqual(rounding.account_id, self.company.sc_rounding_account_id)
        with self.assertRaises(UserError), self.cr.savepoint():
            self.adjust(order, percentage=5)

    def test_history_domain_and_permissions(self):
        move = self.invoice()
        draft = self.invoice()
        move.action_post()
        action = move.invoice_line_ids.action_sc_price_history()
        self.assertIn(('product_id', '=', self.product.id), action['domain'])
        self.assertIn(('move_id.state', '=', 'posted'), action['domain'])
        results = self.env['account.move.line'].search(action['domain'])
        self.assertTrue(move.invoice_line_ids <= results)
        self.assertFalse(draft.invoice_line_ids & results)

    def test_roundoff_invoice_posts_balanced(self):
        move = self.invoice(price=55)
        self.adjust(move, kind='roundoff', amount=.25)
        move.action_post()
        self.assertAlmostEqual(move.amount_residual, 63)
        self.assertAlmostEqual(sum(move.line_ids.mapped('balance')), 0)

    def test_missing_roundoff_account(self):
        self.company.sc_rounding_account_id = False
        with self.assertRaises(UserError), self.cr.savepoint():
            self.adjust(self.invoice(), kind='roundoff', amount=.25)

    def test_fixed_tax_discount_rejected(self):
        fixed = self.tax15.copy({'name': 'Fixed tax', 'amount_type': 'fixed', 'amount': 2})
        with self.assertRaises(UserError), self.cr.savepoint():
            self.adjust(self.invoice(taxes=fixed), percentage=10)
