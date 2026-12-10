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

## Included, not executed here

- 18 Odoo Python integration tests in `tests/test_price_history.py`.
- 1 Hoot browser test in `static/tests/price_history.test.js`.
- Full installation/upgrade/uninstall, database-dependent field/modifier/ACL
  validation and combined third-party view compatibility.

The host repeatedly terminated the PostgreSQL initialization subprocess with
signal 9, including with reduced memory settings. No working temporary database
was created. Consequently there is **no claim of passing ORM or browser tests**.
Odoo 18 has no standalone form-view RelaxNG schema; database-driven installation
is still required for complete form/field validation. See README for test commands.
