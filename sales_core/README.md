# Sales Core — Odoo 18

Installable addon for quotations, sales orders and customer invoices.

## Features

- **Auto Last Invoice Price** option on quotations, sales orders and draft customer invoices. Prefer the selected customer's latest posted item invoice price; otherwise use the latest eligible company invoice price. Copy **unit price only**, leaving discount handling unchanged.
- Header **Discount** button: Global Discount (%) or Fixed Amount.
- Fixed Amount means a reduction of the **tax-inclusive item total**. Example: items 100 + VAT 15 = 115; fixed discount 11.50 gives 103.50.
- Global percentage applies after existing item discounts. It uses separate adjustment lines for each tax set, preserving those taxes. A percentage entered here is a percentage of the eligible item value, not a new percentage written over existing item discounts.
- Header **Manual Round-off** button: positive amount plus Deduct/Add. 63.25 minus 0.25 = 63.00. Round-off has no tax; the VAT amount stays unchanged. It is a normal accounting adjustment line, not Odoo's automatic cash rounding.
- Item **Price History** icon: posted invoices and credit notes for that exact product variant, all customers within existing access rules. Shows customer, invoice/date, quantity, unit, currency, price, discount, tax and totals. Search by customer or invoice. Credit notes are identified by their document numbers and can be filtered separately.
- Sales > Item Invoice Price History provides the list for all items.
- Adjustment lines flow into invoices through Odoo's normal order invoicing.
- Printed quotations and sales orders use your supplied bilingual `sale.report_saleorder_document.xml` design: company letterhead, seller/buyer registers, nine-column item table, notes, totals, amount in words and signatures. Global Discount and Manual Round-off have bilingual labels.
- Standard account invoices use the same fonts, party panels, grid and signatures while retaining native totals, payments, terms and payment QR content.
- The included **Sales Core - Saudi Bilingual Print** companion addon applies the same style to the Saudi/GCC invoice route and preserves the localization's title, QR block, legal notice, issue timestamp and payment content. Install it when Saudi localization is installed.

## Installation and setup

1. Back up the database and install on an Odoo 18 staging database first.
2. Copy the `sales_core` and `sales_core_sa_print` directories into a configured addons directory; restart Odoo.
3. Update the Apps list and install **Sales Core** (remove the Apps search filter if needed).
4. As an administrator/accounting manager, open Settings > Users & Companies > Companies > your company > Sales Core. Set **Manual Round-off Account**, separately for each company.
5. Configure the income account on the **Global Discount** service product (or its product category) for each company. The **Manual Round-off** product is supplied too; its invoice account is explicitly taken from the company setting.
6. Price History is visible to Sales and Invoicing users and accounting readers. Odoo's Sales module already grants salespeople limited read access to invoice lines; normal record rules still determine which history rows they can see. This addon adds no accounting access grants and does not bypass those rules.
7. For Saudi companies using `l10n_sa`, install **Sales Core - Saudi Bilingual Print** too. Its auto-install flag also enables it when both dependencies are installed and the Apps list has been updated. If upgrading from Sales Core 18.0.1.0.0, upgrade Sales Core to load the report templates.

## Usage

### Automatic last-price filling

Enable **Auto Last Invoice Price** on the document before selecting items. To enable it by default on new documents, go to Settings > Users & Companies > Companies > your company > Sales Core and enable **Auto Last Invoice Price by Default**.

For example, if this customer previously bought WD40 at 15 SR, a new WD40 line uses 15 SR even if another customer's newer invoice price is 19 SR. If this customer has no WD40 invoice, the latest eligible item invoice price is used instead. If there is no history, Odoo's normal price stays in place. A zero-price sale is valid history.

Only the source invoice's **Unit Price** is copied. Its line discount is not copied or deducted from that price, and global discounts are not allocated into item prices. Standard destination discounts remain under Odoo's normal handling.

The lookup uses the exact product variant and the same company, and groups child contacts under their commercial customer. It selects posted customer invoices up to the document date, ordered by invoice date and then latest line ID. Credit notes, drafts, cancelled invoices, adjustments, downpayments and nonpositive quantities are excluded. Units and currencies are converted to the destination document at its date, and price-included taxes are normalized where needed. Currency rates must be configured in Odoo. Normal access rules apply, so only invoice history visible to the current user can supply a price.

Manual sales price edits remain protected by Odoo's normal price handling. An invoice created from a sales order keeps the agreed order-line prices. Select the customer and enable the option before adding items. Changing the checkbox/customer/date does not reprice an existing document in bulk; add a new item line for a fresh lookup. The company setting defaults off and does not turn the option on for existing documents.

### Price history and adjustments

Price History opens a read-only list dialog using the currently selected product, including on unsaved lines/documents. It does not save the document or leave its editing screen. Select an existing product first.

Save the quotation, order or invoice before using the header Discount or Manual Round-off button. Apply again to replace the adjustment of that type; enter zero to remove it. Discounts and round-off are separate, so replacing a discount preserves the round-off, and vice versa.

For 18.0.1.2.1, deploy the code and **upgrade Sales Core before starting normal web workers**, then press Ctrl+F5. New stored fields require a database upgrade; starting normal workers with new code and an old schema can cause an UndefinedColumn error even on the login page. Restarting or refreshing alone does not update stored fields/views/actions. The widget appears as a Price History column; enable it from the optional-columns menu if you previously hid it.

For a Linux service deployment: take a backup, stop the Odoo service, run the service's Python/odoo-bin with its existing configuration plus `-d EXACT_DATABASE_NAME -u sales_core --stop-after-init --no-http --workers=0 --max-cron-threads=0`, and restart the service when the upgrade succeeds. Database names are case-sensitive. If an upgrade fails, inspect its log and fix the reported error before retrying. Use the module upgrade to create the fields and load the views together.

The stored Item Invoice Price History action also has its target set to a popup. This covers menu/direct-action entry points as well as the item button. After upgrading, close any history page opened before the upgrade and reopen history from the invoice's item row.

The history dialog is read-only and does not open journal-item forms or navigate through customer/product links. Close the dialog to resume editing the same unsaved document.

Discounts are snapshots, like Odoo's built-in sales global discounts. **Reapply after changing items, prices, taxes, item discounts or quantities**, then set the final round-off. Prefer the Sales Core header button; do not combine it with native/manual negative discount lines.

Adjustments are allowed on editable quotations, unlocked orders before any invoice lines exist, and draft customer invoices. After order invoicing starts, adjust the draft invoice. Posted invoices are protected. Credit notes are available in history; use Odoo's normal reversal workflow rather than this wizard to change a posted invoice.

## Scope and accounting considerations

- Standard percentage/division taxes, including included prices, are supported. Fixed/custom tax computations and negative base item lines are rejected for global discounts.
- Fixed discounts are distributed proportionally across tax sets. If tax rounding prevents the exact requested monetary reduction, the operation fails with a message; it does not silently change the requested amount.
- Manual round-off uses the currency precision, and cannot create a negative total. Disable automatic cash rounding before adjusting an invoice with this addon.
- Downpayment lines are excluded from order discount calculations. Adjustments are order-invoiced service lines with quantity 1: on partial deliveries their full value can be invoiced on the first regular invoice. **They are not proportionally spread across partial invoices.** For partial billing, apply the adjustment to each draft invoice as appropriate.
- Different currencies and units are shown explicitly in history; prices are not converted into a common currency or unit.
- Multi-company record rules and standard permissions remain in force. No elevated reads of customer price history are used.
- The original quotation, delivery-slip and HTML concept files in the workspace are preserved. A packaged copy of your quotation design replaces the sale report architecture. The delivery-slip template is a design reference and is not installed or modified by this addon. Existing Studio/custom inherited views may need reconciliation on staging because they can target nodes changed by the print templates.
- Saudi electronic invoicing/XML and tax reporting must be checked against your installed localization on staging. A tax-free manual adjustment line is not a certified implementation of a localization-specific payable-rounding XML element.

## Validation

The delivery includes Odoo integration tests for discounts, mixed/included taxes, replacement/removal, round-off, transfer to invoices, invalid inputs, posted-invoice protection, history filtering/access and HTML report rendering. Frontend regression tests cover clicking Price History on a new quotation or invoice with a new item line, without a save call. The client also forces a popup if another addon supplies a different action target.

Run against a disposable Odoo 18 test database:

```sh
odoo-bin -d sales_core_test --addons-path=/path/to/odoo/addons,/path/to/custom-addons -i sales_core --test-enable --test-tags /sales_core --stop-after-init
```

Run the browser regression tests on an Odoo development/test server at `/web/tests`, filtering for `Price History`. These require the Odoo web test runner.

The isolated widget-logic checks can run without Odoo:

```sh
node --test sales_core/tests/test_price_history_widget.cjs
```

The customer-first selection policy can also be checked without Odoo:

```sh
python sales_core/tests/check_last_price_policy.py
```

Validate standalone list/search views against the installed Odoo version's actual schemas using its Python environment:

```sh
python sales_core/tests/check_view_schemas.py --odoo-root /path/to/odoo
```

This covers the history list/search. Form/inherited views and QWeb rendering still require Odoo's own validation. Version 18.0.1.2.1 removes the invalid list-level `no_open` attribute; field-level `options={'no_open': True}` remains supported. A dedicated list controller prevents opening rows.

For version 18.0.1.2.0, all fourteen local checks passed (seven invoice-selection policy tests and seven history/widget checks). Python/XML parsing, JavaScript syntax, manifest/asset references and package contents are also checked locally. No Odoo server or PostgreSQL runtime is available in the authoring workspace, so the Odoo integration and browser tests have not been executed here. The included Odoo tests cover customer-first/fallback pricing, contacts, free items, source exclusions, unit/currency/tax conversions, manual edits and order-to-invoice price preservation. Before production, verify module installation, automatic pricing in an actual quotation/order/invoice, access with Sales and Invoice users, multi-company isolation, posted journal balancing, partial invoicing behavior, printed documents and your Saudi e-invoicing integration.
