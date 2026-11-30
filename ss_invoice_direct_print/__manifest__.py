{
    "name": "Invoice Direct Print",
    "version": "18.0.1.0.0",
    "category": "Accounting",
    "license": "LGPL-3",
    "depends": ["account"],
    "assets": {
        "web.assets_backend": [
            "odoo18_invoice_direct_print/static/src/invoice_print.js",
            "odoo18_invoice_direct_print/static/src/invoice_print.xml",
        ],
    },
    "installable": True,
}
