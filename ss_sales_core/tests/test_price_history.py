from datetime import date

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import Form, tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestPriceHistory(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env['product.product'].create({
            'name': 'History item', 'list_price': 49, 'invoice_policy': 'order',
            'taxes_id': [Command.clear()],
            'property_account_income_id': cls.company_data['default_account_revenue'].id,
        })
        cls.history = cls.env['ss.sales.price.history']

    def invoice(self, price=100, partner=None, invoice_date='2025-01-01', **values):
        line_values = values.pop('line_values', {})
        move = self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': (partner or self.partner_a).id,
            'invoice_date': invoice_date, 'ss_auto_last_invoice_price': False,
            'invoice_line_ids': [Command.create({
                'product_id': self.product.id, 'quantity': 1, 'price_unit': price,
                'tax_ids': [Command.clear()], **line_values,
            })], **values,
        })
        move.action_post()
        return move

    def last_price(self, partner=None, **values):
        return self.history._last_price(
            self.product, partner or self.partner_a, self.env.company,
            values.get('currency', self.env.company.currency_id),
            values.get('uom', self.product.uom_id),
            values.get('taxes', self.env['account.tax']), date(2025, 6, 1),
        )

    def order(self, **values):
        return self.env['sale.order'].create({
            'partner_id': self.partner_a.id, 'ss_auto_last_invoice_price': True,
            'order_line': [Command.create({'product_id': self.product.id})], **values,
        })

    def test_customer_first_and_discount_not_copied(self):
        self.invoice(100, line_values={'discount': 30})
        self.invoice(200, partner=self.partner_b, invoice_date='2025-02-01')
        self.assertEqual(self.last_price(), 100)
        order = self.order()
        self.assertEqual(order.order_line.price_unit, 100)
        self.assertEqual(order.order_line.discount, 0)

    def test_overall_fallback(self):
        self.invoice(200, partner=self.partner_b)
        self.assertEqual(self.last_price(), 200)
        self.assertEqual(self.order().order_line.price_unit, 200)

    def test_no_history_normal_price(self):
        self.assertIsNone(self.last_price())
        self.assertEqual(self.order().order_line.price_unit, 49)

    def test_invoice_date_then_line_id(self):
        self.invoice(120, invoice_date='2025-02-01')
        self.invoice(100, invoice_date='2025-01-01')
        self.assertEqual(self.last_price(), 120)
        self.invoice(130, invoice_date='2025-02-01')
        self.assertEqual(self.last_price(), 130)

    def test_manual_override_and_existing_line_not_repriced(self):
        self.invoice(100)
        order = self.order()
        order.order_line.price_unit = 77
        self.invoice(200, invoice_date='2025-02-01')
        order.order_line.product_uom_qty = 5
        self.assertEqual(order.order_line.price_unit, 77)
        order.ss_auto_last_invoice_price = False
        order.ss_auto_last_invoice_price = True
        self.assertEqual(order.order_line.price_unit, 77)

    def test_unsaved_form_product_selection_and_quantity(self):
        self.invoice(110)
        with Form(self.env['sale.order']) as form:
            form.partner_id = self.partner_a
            form.ss_auto_last_invoice_price = True
            with form.order_line.new() as line:
                line.product_id = self.product
                self.assertEqual(line.price_unit, 110)
                line.price_unit = 73
                line.product_uom_qty = 3
                self.assertEqual(line.price_unit, 73)

    def test_standalone_invoice_autofill(self):
        self.invoice(110)
        with Form(self.env['account.move'].with_context(default_move_type='out_invoice')) as form:
            form.partner_id = self.partner_a
            form.ss_auto_last_invoice_price = True
            with form.invoice_line_ids.new() as line:
                line.product_id = self.product
                self.assertEqual(line.price_unit, 110)
                line.price_unit = 73
                line.quantity = 3
                self.assertEqual(line.price_unit, 73)

    def test_sale_invoice_preserves_agreed_price(self):
        self.invoice(100)
        order = self.order()
        order.order_line.price_unit = 81
        order.action_confirm()
        self.env.company.ss_auto_last_invoice_price = True
        invoice = order._create_invoices()
        self.assertEqual(invoice.invoice_line_ids.price_unit, 81)

    def test_company_default_only_new_documents(self):
        old = self.order(ss_auto_last_invoice_price=False)
        self.env.company.ss_auto_last_invoice_price = True
        self.assertTrue(self.env['sale.order'].default_get(['ss_auto_last_invoice_price'])['ss_auto_last_invoice_price'])
        self.assertTrue(self.env['account.move'].default_get(['ss_auto_last_invoice_price'])['ss_auto_last_invoice_price'])
        self.assertFalse(old.ss_auto_last_invoice_price)

    def test_excludes_drafts_refunds_downpayments_and_adjustments(self):
        valid = self.invoice(100)
        draft = valid.copy({'invoice_date': '2025-03-01'})
        draft.invoice_line_ids.price_unit = 900
        self.invoice(800, invoice_date='2025-03-02', move_type='out_refund')
        self.invoice(700, invoice_date='2025-03-03', line_values={'is_downpayment': True})
        self.assertEqual(self.last_price(), 100)
        self.product.product_tmpl_id.ss_exclude_price_history = True
        self.assertIsNone(self.last_price())

    def test_standard_discount_product_excluded(self):
        self.invoice(100)
        self.env.company.sale_discount_product_id = self.product
        self.assertIsNone(self.last_price())

    def test_uom_conversion(self):
        self.invoice(10)
        self.assertAlmostEqual(self.last_price(uom=self.env.ref('uom.product_uom_dozen')), 120)

    def test_tax_included_to_excluded_and_back(self):
        tax = self.env['account.tax'].create({
            'name': 'Included 15%', 'amount': 15, 'type_tax_use': 'sale',
            'price_include_override': 'tax_included',
        })
        self.invoice(115, line_values={'tax_ids': [Command.set(tax.ids)], 'discount': 20})
        self.assertAlmostEqual(self.last_price(), 100)
        self.assertAlmostEqual(self.last_price(taxes=tax), 115)

    def test_currency_conversion_at_target_date(self):
        foreign = self.env.ref('base.EUR')
        if foreign == self.env.company.currency_id:
            foreign = self.env.ref('base.USD')
        foreign.active = True
        self.env['res.currency.rate'].create({
            'currency_id': foreign.id, 'company_id': self.env.company.id,
            'name': '2025-01-01', 'rate': 2,
        })
        self.invoice(100)
        expected = self.env.company.currency_id._convert(100, foreign, self.env.company, date(2025, 6, 1), round=False)
        self.assertAlmostEqual(self.last_price(currency=foreign), expected)

    def test_history_readonly_filters_and_no_document_id(self):
        self.invoice(100)
        self.invoice(200, partner=self.partner_b, invoice_date='2025-02-01')
        result = self.history.get_history(self.product.id, self.env.company.id, customer='partner_a', date_to='2025-01-31')
        self.assertEqual(len(result['rows']), 1)
        self.assertEqual(result['rows'][0]['unit_price'], 100)
        self.assertIn('total', result['rows'][0])

    def test_forbidden_company(self):
        other = self.env['res.company'].create({'name': 'Not enabled'})
        with self.assertRaises(AccessError):
            self.history.with_context(allowed_company_ids=self.env.company.ids).get_history(self.product.id, other.id)

    def test_variant_isolation_and_zero_price(self):
        self.invoice(0)
        self.assertEqual(self.last_price(), 0)
        self.assertEqual(self.order().order_line.price_unit, 0)
        other = self.product.copy({'name': 'Different variant'})
        self.assertIsNone(self.history._last_price(
            other, self.partner_a, self.env.company, self.env.company.currency_id,
            other.uom_id, self.env['account.tax'], date(2025, 6, 1),
        ))

    def test_no_accounting_access_and_record_rules(self):
        self.invoice(100)
        reader = self.env['res.users'].create({
            'name': 'Sales history test', 'login': 'ss_history_reader',
            'company_id': self.env.company.id,
            'company_ids': [Command.set(self.env.company.ids)],
            'groups_id': [Command.set(self.env.ref('base.group_user').ids)],
        })
        service = self.history.with_user(reader)
        with self.assertRaises(AccessError):
            service.get_history(self.product.id, self.env.company.id)
        self.assertIsNone(service._last_price(
            self.product, self.partner_a, self.env.company, self.env.company.currency_id,
            self.product.uom_id, self.env['account.tax'], date(2025, 6, 1),
        ))
        reader.groups_id += self.env.ref('account.group_account_invoice')
        self.env['ir.rule'].create({
            'name': 'Hide invoice lines for history test',
            'model_id': self.env['ir.model']._get_id('account.move.line'),
            'domain_force': "[('id', '=', -1)]",
        })
        self.assertEqual(service.get_history(self.product.id, self.env.company.id)['rows'], [])
