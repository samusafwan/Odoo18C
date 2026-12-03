{
    "name": "Sales Invoice Report",
    "version": "18.0.2.0.0",
    "category": "Accounting/Accounting",
    "summary": "List posted customer invoices for today or a selected date range",
    "depends": ["account"],
    "data": [
        "security/ir.model.access.csv",
        "report/sales_invoice_report.xml",
        "views/sales_invoice_report_views.xml",
    ],
    "license": "LGPL-3",
    "installable": True,
}
