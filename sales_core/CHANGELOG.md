# Changes

## 18.0.1.2.1

- Fix upgrade-blocking history XML: Odoo 18 does not allow `no_open` on the list element.
- Use supported `js_class` with a read-only list controller to prevent row navigation.
- Validate standalone list/search views against Odoo's Relax NG schemas, and add regression checks for row navigation and the invalid attribute.
- Add a target-server schema check and correct deployment instructions for new stored fields.

## 18.0.1.2.0

- Add optional Auto Last Invoice Price on quotations, orders and draft customer invoices, with a company default.
- Prefer the same item's latest posted invoice for the customer's commercial account; otherwise use the latest visible posted invoice for the item in the same company.
- Copy unit price only. Do not copy the old invoice discount or allocate global discounts into the unit price.
- Use history as of the document date. Ignore drafts, credit notes, adjustment/downpayment lines, nonpositive quantities and incompatible units.
- Convert units/currencies and normalize price-included taxes when needed. Keep normal prices when no eligible history exists.
- Preserve manually entered sales prices and prices transferred from sales orders to invoices.
- Add seven runtime-independent policy tests and Odoo integration tests for pricing and conversions.

## 18.0.1.1.3

- Set the stored Item Invoice Price History action to open in a popup too. Previously only the item widget and Python helpers enforced a popup, so direct/menu/older entry points could replace the invoice screen.
- Add a regression check for the stored action alongside the unsaved-line checks. It fails on 18.0.1.1.2 and passes with this fix.

Upgrade Sales Core on the database to update the stored action. Restarting Odoo or refreshing the browser alone cannot apply this action change.

## 18.0.1.1.2

- Price History reads the selected product from the current row, without requiring a saved line or document.
- The client and server both open history in a popup, leaving the quotation/order/invoice open with its edits.
- The read-only history list prevents row/link navigation into journal items and related records.
- Show history to Sales users who already have standard invoice-line read access; preserve normal accounting permissions and record rules.
- Explicitly scope the popup to the active allowed companies and the selected product's posted invoices/credit notes.
- Keep the bilingual report designs, global discounts and manual round-off behavior.
- Add six isolated widget tests and Odoo browser regression tests for new quotation/invoice lines. Add server tests for invalid product identifiers and standard user access.

Upgrade the existing Sales Core module after restarting Odoo, then hard-refresh the browser. Copying files and restarting alone does not update stored views or asset declarations.
