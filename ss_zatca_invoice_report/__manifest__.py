# -*- coding: utf-8 -*-
{
    "name": "Saudi ZATCA Invoice Report",
    "summary": "Professional bilingual Saudi Arabia ZATCA-compliant invoice report for Odoo 18 Community",
    "description": """
Saudi Arabia ZATCA Invoice Report
=================================

This module customizes the Saudi/GCC invoice PDF used in Odoo 18.

Features:
- English and Arabic bilingual invoice layout
- RTL support for Arabic labels
- Saudi green professional invoice design
- Company, customer, invoice, line, totals, notes, and payment terms sections
- Saudi QR code displayed only for posted invoices
- Uses Odoo Saudi localization fields where available
- No technical UUID/hash/cryptographic metadata block shown
    """,
    "version": "18.0.1.0.0",
    "category": "Accounting/Accounting",
    "author": "Hanfasy",
    "license": "LGPL-3",
    "depends": [
        "account",
        "l10n_gcc_invoice",
        "l10n_sa",
    ],
    "data": [
        "views/account_move_views.xml",
        "views/report_invoice.xml",
    ],
    "assets": {
        "web.report_assets_common": [
            "ss_zatca_invoice_report/static/src/css/zatca_invoice.css",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
