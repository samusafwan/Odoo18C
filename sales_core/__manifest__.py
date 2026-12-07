{
    'name': 'Sales Core',
    'version': '18.0.1.0.0',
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
    ],
    'installable': True,
    'application': False,
}
