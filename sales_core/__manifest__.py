{
    'name': 'Sales Core',
    'version': '18.0.1.2.1',
    'summary': 'Document discounts, manual round-off and item invoice price history',
    'category': 'Sales/Sales',
    'license': 'LGPL-3',
    'depends': ['sale_management', 'account'],
    'data': [
        'security/ir.model.access.csv',
        'data/products.xml',
        'views/company.xml',
        'views/history.xml',
        'wizard/adjustment_views.xml',
        'views/documents.xml',
        'report/standard_layout.xml',
        'report/sale_report.xml',
        'report/invoice_report.xml',
    ],
    'installable': True,
    'assets': {
        'web.assets_backend': [
            'sales_core/static/src/fields/price_history_list.js',
            'sales_core/static/src/fields/price_history.js',
            'sales_core/static/src/fields/price_history.xml',
        ],
        'web.assets_unit_tests': [
            'sales_core/static/src/fields/price_history_list.js',
            'sales_core/static/src/fields/price_history.js',
            'sales_core/static/src/fields/price_history.xml',
            'sales_core/static/tests/price_history.test.js',
        ],
    },
    'application': False,
}
