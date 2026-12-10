{
    'name': 'SS Sales Core',
    'version': '18.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Unsaved-line invoice price history and optional last-invoice pricing',
    'description': 'Posted customer invoice price history and optional unit-price filling for sales and customer invoices. See README.md for setup and usage.',
    'license': 'LGPL-3',
    'depends': ['sale_management', 'account'],
    'data': ['views/sales_core_views.xml'],
    'assets': {
        'web.assets_backend': [
            'ss_sales_core/static/src/price_history.js',
            'ss_sales_core/static/src/price_history.xml',
        ],
        'web.assets_unit_tests': ['ss_sales_core/static/tests/price_history.test.js'],
    },
    'installable': True,
    'application': False,
}
