from odoo import Command
from odoo.tests import tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestLastInvoicePrice(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data['company']
        cls.tax = cls.env['account.tax'].create({
            'name': 'Last Price VAT 15%', 'amount': 15, 'amount_type': 'percent',
            'type_tax_use': 'sale', 'company_id': cls.company.id,
            'price_include_override': 'tax_excluded',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Last Price Test Item', 'type': 'service', 'invoice_policy': 'order',
            'list_price': 100, 'taxes_id': [Command.set(cls.tax.ids)],
            'property_account_income_id': cls.company_data['default_account_revenue'].id,
        })

    def invoice(self, price=15, partner=None, date='2026-01-01', post=True,
                discount=0, taxes=None, uom=None, kind=False, move_type='out_invoice', currency=None):
        move = self.env['account.move'].create({
            'company_id': self.company.id,
            'journal_id': self.company_data['default_journal_sale'].id,
            'partner_id': (partner or self.partner_a).id,
            'move_type': move_type, 'invoice_date': date, 'sc_auto_last_price': False,
            'currency_id': (currency or self.company.currency_id).id,
            'invoice_line_ids': [Command.create({
                'product_id': self.product.id, 'price_unit': price, 'quantity': 1,
                'discount': discount, 'sc_adjustment_kind': kind,
                'product_uom_id': (uom or self.product.uom_id).id,
                'account_id': self.company_data['default_account_revenue'].id,
                'tax_ids': [Command.set((taxes if taxes is not None else self.tax).ids)],
            })],
        })
        if post:
            move.action_post()
        return move

    def price(self, partner=None, uom=None, taxes=None, date='2026-01-10'):
        return self.env['account.move.line']._sc_last_invoice_price(
            self.product, partner or self.partner_a, self.company,
            self.company.currency_id, uom or self.product.uom_id, date,
            taxes if taxes is not None else self.tax,
        )

    def order(self, enabled=True, explicit_price=None):
        line = {'product_id': self.product.id, 'product_uom_qty': 1}
        if explicit_price is not None:
            line['price_unit'] = explicit_price
        return self.env['sale.order'].create({
            'partner_id': self.partner_a.id, 'company_id': self.company.id,
            'date_order': '2026-01-10 12:00:00', 'sc_auto_last_price': enabled,
            'order_line': [Command.create(line)],
        })

    def test_customer_price_preferred_over_newer_other_customer_price(self):
        self.invoice(price=12)
        self.invoice(price=15, date='2026-01-03')
        self.invoice(price=19, partner=self.partner_b, date='2026-01-08')
        self.assertEqual(self.price(), 15)

    def test_fallback_latest_invoice_and_no_history(self):
        self.assertIsNone(self.price())
        self.invoice(price=19, partner=self.partner_b)
        self.assertEqual(self.price(), 19)

    def test_customer_contacts_share_commercial_history(self):
        self.invoice(price=15)
        contact = self.env['res.partner'].create({'name': 'Test contact', 'parent_id': self.partner_a.id})
        self.assertEqual(self.price(partner=contact), 15)

    def test_zero_unit_price_is_copied(self):
        self.invoice(price=0)
        self.assertEqual(self.price(), 0)

    def test_credit_draft_adjustment_and_future_invoices_ignored(self):
        self.invoice(price=15)
        self.invoice(price=70, date='2026-01-05', post=False)
        self.invoice(price=80, date='2026-01-06', move_type='out_refund')
        self.invoice(price=90, date='2026-01-07', kind='discount')
        self.invoice(price=100, date='2026-01-20')
        self.assertEqual(self.price(), 15)

    def test_discount_percentage_is_not_used_to_reduce_unit_price(self):
        self.invoice(price=20, discount=50)
        self.assertEqual(self.price(), 20)

    def test_unit_conversion(self):
        self.invoice(price=120, uom=self.env.ref('uom.product_uom_dozen'))
        self.assertAlmostEqual(self.price(), 10)

    def test_currency_conversion(self):
        foreign = self.env.ref('base.EUR')
        if foreign == self.company.currency_id:
            foreign = self.env.ref('base.USD')
        foreign.active = True
        self.env['res.currency.rate'].create({
            'currency_id': foreign.id, 'company_id': self.company.id,
            'name': '2026-01-01', 'rate': 0.5,
        })
        self.invoice(price=20, currency=foreign)
        expected = foreign._convert(20, self.company.currency_id, self.company, '2026-01-10', round=False)
        self.assertAlmostEqual(self.price(), expected)

    def test_tax_included_to_excluded_and_back(self):
        included = self.tax.copy({'name': 'Last Price Included VAT', 'price_include_override': 'tax_included'})
        self.invoice(price=115, taxes=included)
        self.assertAlmostEqual(self.price(), 100)
        self.invoice(price=100, date='2026-01-03')
        self.assertAlmostEqual(self.price(taxes=included), 115)

    def test_option_default_and_override(self):
        self.company.sc_auto_last_price = True
        order = self.env['sale.order'].create({'partner_id': self.partner_a.id, 'company_id': self.company.id})
        self.assertTrue(order.sc_auto_last_price)
        order.sc_auto_last_price = False
        self.assertFalse(order.sc_auto_last_price)

    def test_automatic_order_price_and_manual_override(self):
        self.invoice(price=15, discount=50)
        order = self.order()
        self.assertEqual(order.order_line.price_unit, 15)
        self.assertEqual(order.order_line.discount, 0)
        order.order_line.price_unit = 27
        order.order_line.product_uom_qty = 2
        self.assertEqual(order.order_line.price_unit, 27)

    def test_disabled_option_keeps_normal_price(self):
        self.invoice(price=15)
        order = self.order(enabled=False)
        self.assertEqual(order.order_line.price_unit, 100)

    def test_standalone_invoice_auto_fills_unit_price_only(self):
        self.invoice(price=15, discount=50)
        move = self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': self.partner_a.id,
            'company_id': self.company.id, 'invoice_date': '2026-01-10',
            'sc_auto_last_price': True,
            'invoice_line_ids': [Command.create({'product_id': self.product.id, 'quantity': 1})],
        })
        self.assertEqual(move.invoice_line_ids.price_unit, 15)
        self.assertEqual(move.invoice_line_ids.discount, 0)

    def test_sales_invoice_preserves_agreed_price(self):
        self.invoice(price=15)
        order = self.order()
        order.order_line.price_unit = 27
        order.action_confirm()
        self.invoice(price=77, date='2026-01-09')
        move = order._create_invoices()
        self.assertTrue(move.sc_auto_last_price)
        self.assertEqual(move.invoice_line_ids.filtered(lambda line: line.product_id == self.product).price_unit, 27)
