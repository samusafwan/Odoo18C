# Changes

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
