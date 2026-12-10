# Validation record

Validation date: 2026-12-10.

Reference: official Odoo Community `18.0`, commit
`aa9a465bcec22876565f31d3664cfb04b2d16a8f`.

## Executed successfully

- Python syntax compilation/parsing for the addon and tests.
- Addon model imports under the actual Odoo 18 Python runtime.
- Odoo 18 executable starts and reports `Odoo Server 18.0` with the reference
  checkout and a temporary environment using Odoo's pinned Python requirements.
- Manifest data/asset path existence checks.
- Server XML validated with Odoo 18's actual `odoo/import_xml.rng`.
- All four inherited views applied to their actual upstream parent architectures
  using Odoo's `apply_inheritance_specs`: sale order, invoice, settings and product.
- Resulting embedded lists checked against Odoo 18's actual
  `odoo/addons/base/rng/list_view.rng`, with relational subviews validated separately.
  The upstream invoice analytic field's pre-existing `business_domain_compute`
  attribute is omitted for this standalone schema check because base's RNG does not
  declare that widget extension. No addon-introduced attributes are omitted.
- Owl template XML parsing.
- Node syntax checks for the Owl component and Hoot test.

## Executed on the deployment server

Runtime: Odoo 18 Community checkout HEAD
`f956c9c89d50a7db7238de9fff1311a3bc9b2453`, using the server's Odoo virtual
environment and a separate test database. No integration tests ran in `mmt`.

- Fresh addon installation, including database-driven field/modifier/view validation.
- Addon upgrade, including all inherited views.
- All **18 Python integration tests passed: 0 failures, 0 errors**.
  The final suite completed on 2026-12-10 at 14:13 UTC (17:13 Asia/Riyadh),
  with 18 post-install tests in 225.30 seconds and 6,827 queries.
- The unsaved-quotation regression also passed independently after ensuring history
  is applied after Odoo's final product-selection price reset.

Coverage includes customer-first history, fallback, no history, discounts,
invoice date and line-ID ordering, manual overrides, unsaved sale and invoice
forms, agreed sales-order invoice prices, company defaults and restrictions,
exclusions, currency/UoM/tax conversions, zero prices, variant isolation, ACLs
and record rules. Standalone invoices remain eligible when there is no linked
sales-order line; only actual down-payment links are excluded.

## Included, not executed here

- 1 Hoot browser test in `static/tests/price_history.test.js`.
- Uninstall execution and broader compatibility with unrelated third-party addons.

Odoo 18 has no standalone form-view RelaxNG schema. The installation/upgrade
above performed its full database-driven form/field validation. See README for
commands to repeat the integration and browser tests.
