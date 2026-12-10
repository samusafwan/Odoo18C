# SS Sales Core — Odoo 18 Community

Read-only posted customer invoice history on quotation, sales-order and customer
invoice product lines, plus optional last-invoice unit-price filling.

## Install

1. Copy the `ss_sales_core` directory into a configured custom addons directory.
   Keep the existing repository modules alongside it; this module does not modify them.
2. Restart Odoo, enable developer mode, update the Apps list and install **SS Sales Core**.
   Dependencies `sale_management` and `account` are installed automatically.
3. Alternatively, with the Odoo service stopped:

   ```sh
   ./odoo-bin -c /etc/odoo.conf -d YOUR_DATABASE -i ss_sales_core --stop-after-init
   ```

4. Restart the service and refresh the browser to load the new assets.
5. In **Sales → Configuration → Settings → Item Price History**, set **Auto Last
   Invoice Price** for each company. The initial default is off. New quotations and
   customer invoices inherit their company's default. Set the option on a document
   before selecting products to opt that document in.
6. On custom discount, rounding or adjustment products, enable **Exclude from Sales
   Price History** on the product form. Arbitrarily named third-party adjustment
   products cannot reliably be identified automatically. Standard Odoo discount
   products, down payments and non-product rounding lines are already excluded.

## Usage and pricing policy

- **Price History** opens an Owl dialog over the current document. It reads the
  selected variant and company from client-side line data, including unsaved lines;
  no document ID, save, server action, wizard creation or document write is needed.
  Filters accept customer name text and inclusive invoice-date bounds. Results are
  paged in batches of 80, newest invoice date first, then newest invoice-line ID.
- Columns: invoice number/date, invoice customer, quantity, UoM, currency,
  undiscounted unit price, discount %, and tax-inclusive line total in the original
  invoice currency. Rows cannot be edited or opened for modification from this dialog.
- With the document option enabled, a newly selected variant uses the customer's
  most recent eligible posted invoice line, or the latest eligible line for any
  customer in the same company. Customer matching uses the commercial customer,
  so that invoice/delivery contacts of the same customer share prices.
- Eligibility excludes drafts, cancellations, credit notes, down payments,
  non-product lines, non-positive quantities, standard discount products and products
  explicitly flagged as adjustments. Only accessible invoice lines are considered.
- Without eligible history, standard Odoo product/pricelist pricing remains.
  A historical zero unit price is valid. Historical discounts are never copied;
  existing/current Odoo discount rules remain in effect independently.
- Historical included taxes are removed from the **undiscounted** unit price.
  The net price is converted to the destination UoM and currency using Odoo's rate
  on the destination invoice/order date (today when unset), then the destination
  line's included taxes are added. The source and destination taxes can differ.
  Intermediate unit prices are not currency-rounded; Odoo rounds document totals.
- Price filling occurs when selecting a product, including on editable sent
  quotations and sales orders. Quantity, customer, date, tax, UoM, currency and option
  changes do not trigger another history lookup for an already selected product.
  Manually review the price when changing those pricing terms on an existing line.
  Choose a different product and reselect to request a fresh history lookup.
- Existing and manually overridden line prices are preserved during ordinary edits.
  Switching the option on or changing its company default never retroactively
  reprices existing lines. Invoices linked to sales-order lines retain their agreed
  order prices. Explicit prices supplied through imports/API creation are retained.
- No accounting privileges are granted by this addon. History queries use the
  current user's ACLs, record rules and enabled companies, with no `sudo` or raw-SQL
  price lookup. Without accounting read access, automatic pricing retains standard
  Odoo prices; the dialog displays an access error. It does not expose hidden prices.
  The only SQL initializes product-selection tracking on existing lines at module
  installation/upgrade; it never changes their prices.

## Upgrade

Back up the database, replace the module directory, stop Odoo and run:

```sh
./odoo-bin -c /etc/odoo.conf -d YOUR_DATABASE -u ss_sales_core --stop-after-init
```

Restart Odoo and refresh browser assets. Existing documents keep their option and
prices; company defaults affect newly created documents only.

## Uninstall

In Apps, remove the Apps filter, find **SS Sales Core**, and choose **Uninstall**.
Odoo removes its views and custom configuration/tracking fields. Existing normal
Odoo unit prices and accounting/sales records remain. Uninstall does not restore
earlier prices. Refresh the browser after uninstalling.

## Tests and verification

See [VALIDATION.md](VALIDATION.md) for what was actually executed and its limits.

Run the 18 Python integration tests on a disposable Odoo 18 database:

```sh
./odoo-bin --addons-path=addons,/path/to/Odoo18C -d ss_sales_core_test \
  -i ss_sales_core --test-enable --test-tags /ss_sales_core \
  --stop-after-init --without-demo=all
```

The tests cover customer priority, company-wide fallback, no history, discounts,
date/ID ordering, manual overrides, unsaved onchange forms, standalone invoice
pricing, sales-order invoice prices, company defaults, exclusions, UoM and currency
conversion, included taxes, zero prices, variant isolation, access and record rules.

The Hoot browser test in `static/tests/price_history.test.js` opens and closes
history for a new unsaved parent and line, rejects any save RPC and checks that
the unsaved quantity survives. On a running Odoo 18 test database, open
`/web/tests?module=ss_sales_core` and run the module's tests.

Source-based XML/schema checks can run without PostgreSQL:

```sh
python3 ss_sales_core/tools/validate_source.py /path/to/odoo18
node --check ss_sales_core/static/src/price_history.js
node --check ss_sales_core/static/tests/price_history.test.js
```

Before production installation, run integration/browser tests and exercise the
addon with your installed third-party modules in a staging copy of the database.
