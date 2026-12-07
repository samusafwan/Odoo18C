# Sales Core — Odoo 18

Installable addon for quotations, sales orders and customer invoices.

## Features

- Header **Discount** button: Global Discount (%) or Fixed Amount.
- Fixed Amount means a reduction of the **tax-inclusive item total**. Example: items 100 + VAT 15 = 115; fixed discount 11.50 gives 103.50.
- Global percentage applies after existing item discounts. It uses separate adjustment lines for each tax set, preserving those taxes. A percentage entered here is a percentage of the eligible item value, not a new percentage written over existing item discounts.
- Header **Manual Round-off** button: positive amount plus Deduct/Add. 63.25 minus 0.25 = 63.00. Round-off has no tax; the VAT amount stays unchanged. It is a normal accounting adjustment line, not Odoo's automatic cash rounding.
- Item **Price History** icon: posted invoices and credit notes for that exact product variant, all customers within existing access rules. Shows customer, invoice/date, quantity, unit, currency, price, discount, tax and totals. Search by customer or invoice. Credit notes are identified by their document numbers and can be filtered separately.
- Sales > Item Invoice Price History provides the list for all items.
- Adjustment lines flow into invoices through Odoo's normal order invoicing. Standard printed reports include them as document lines; this addon does not replace report templates.

## Installation and setup

1. Back up the database and install on an Odoo 18 staging database first.
2. Copy the `sales_core` directory into a configured addons directory; restart Odoo.
3. Update the Apps list and install **Sales Core** (remove the Apps search filter if needed).
4. As an administrator/accounting manager, open Settings > Users & Companies > Companies > your company > Sales Core. Set **Manual Round-off Account**, separately for each company.
5. Configure the income account on the **Global Discount** service product (or its product category) for each company. The **Manual Round-off** product is supplied too; its invoice account is explicitly taken from the company setting.
6. Users need normal Sales/Invoicing access. Price History requires existing invoice read access; this addon does not grant sales staff unrestricted access to accounting or other companies. Grant suitable standard accounting rights only to staff who should see invoice history.

## Usage

Save the quotation, order or invoice. Use the header Discount or Manual Round-off button. Apply again to replace the adjustment of that type; enter zero to remove it. Discounts and round-off are separate, so replacing a discount preserves the round-off, and vice versa.

Discounts are snapshots, like Odoo's built-in sales global discounts. **Reapply after changing items, prices, taxes, item discounts or quantities**, then set the final round-off. Prefer the Sales Core header button; do not combine it with native/manual negative discount lines.

Adjustments are allowed on editable quotations, unlocked orders before any invoice lines exist, and draft customer invoices. After order invoicing starts, adjust the draft invoice. Posted invoices are protected. Credit notes are available in history; use Odoo's normal reversal workflow rather than this wizard to change a posted invoice.

## Scope and accounting considerations

- Standard percentage/division taxes, including included prices, are supported. Fixed/custom tax computations and negative base item lines are rejected for global discounts.
- Fixed discounts are distributed proportionally across tax sets. If tax rounding prevents the exact requested monetary reduction, the operation fails with a message; it does not silently change the requested amount.
- Manual round-off uses the currency precision, and cannot create a negative total. Disable automatic cash rounding before adjusting an invoice with this addon.
- Downpayment lines are excluded from order discount calculations. Adjustments are order-invoiced service lines with quantity 1: on partial deliveries their full value can be invoiced on the first regular invoice. **They are not proportionally spread across partial invoices.** For partial billing, apply the adjustment to each draft invoice as appropriate.
- Different currencies and units are shown explicitly in history; prices are not converted into a common currency or unit.
- Multi-company record rules and standard permissions remain in force. No elevated reads of customer price history are used.
- Custom bilingual reports already in this workspace are not modified. Verify their output on staging.
- Saudi electronic invoicing/XML and tax reporting must be checked against your installed localization on staging. A tax-free manual adjustment line is not a certified implementation of a localization-specific payable-rounding XML element.

## Validation

The delivery includes Odoo integration tests for discounts, mixed/included taxes, replacement/removal, round-off, transfer to invoices, invalid inputs, posted-invoice protection and history filtering.

Run against a disposable Odoo 18 test database:

```sh
odoo-bin -d sales_core_test --addons-path=/path/to/odoo/addons,/path/to/custom-addons -i sales_core --test-enable --test-tags /sales_core --stop-after-init
```

No Odoo server or PostgreSQL runtime is available in the authoring workspace, so these integration tests have not been executed here. Python/XML parsing, manifest references and package contents are checked locally. Before production, verify module installation, access with an actual Sales user and an Invoice user, multi-company isolation, posted journal balancing, partial invoicing behavior, printed documents and your Saudi e-invoicing integration.
