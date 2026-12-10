#!/usr/bin/env python3
"""Validate against an actual Odoo 18 checkout without a database.

Usage: python tools/validate_source.py /path/to/odoo18
Requires Odoo's Python dependencies. Full ORM view validation still requires
installing the addon in Odoo; form views have no RelaxNG schema in Odoo 18.
"""
import ast
import copy
from pathlib import Path
import sys

from lxml import etree

source = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(source))
from odoo.tools.template_inheritance import apply_inheritance_specs  # noqa: E402

addon = Path(__file__).resolve().parents[1]
for path in addon.rglob('*.py'):
    ast.parse(path.read_text(), filename=str(path))
print('PASS: Python syntax')

manifest = ast.literal_eval((addon / '__manifest__.py').read_text())
for path in manifest['data']:
    assert (addon / path).is_file(), path
for paths in manifest['assets'].values():
    for path in paths:
        assert (addon.parent / path).is_file(), path
print('PASS: manifest references')

document = etree.parse(str(addon / 'views/sales_core_views.xml'))
schema = etree.RelaxNG(etree.parse(str(source / 'odoo/import_xml.rng')))
schema.assertValid(document)
etree.parse(str(addon / 'static/src/price_history.xml'))
print('PASS: actual Odoo import_xml.rng and Owl XML parsing')

records = {}
for module in ('base', 'product', 'sale', 'account'):
    root = source / ('odoo/addons/base' if module == 'base' else f'addons/{module}')
    for path in root.rglob('*.xml'):
        try:
            tree = etree.parse(str(path))
        except etree.XMLSyntaxError:
            continue
        for record in tree.xpath('//record[@model="ir.ui.view"][@id]'):
            key = record.get('id')
            records[key if '.' in key else f'{module}.{key}'] = record


def architecture(xmlid):
    record = records[xmlid]
    arch = record.find("field[@name='arch']")
    inherited = record.find("field[@name='inherit_id']")
    if inherited is None:
        return copy.deepcopy(arch[0])
    parent = inherited.get('ref')
    if '.' not in parent:
        parent = xmlid.split('.')[0] + '.' + parent
    specs = etree.Element('data')
    specs.extend(copy.deepcopy(list(arch)))
    return apply_inheritance_specs(architecture(parent), specs)


list_schema = etree.RelaxNG(etree.parse(str(source / 'odoo/addons/base/rng/list_view.rng')))
for record in document.xpath('//record'):
    root = architecture(record.find("field[@name='inherit_id']").get('ref'))
    arch = record.find("field[@name='arch']")
    specs = etree.Element('data')
    specs.extend(copy.deepcopy(list(arch)))
    combined = apply_inheritance_specs(root, specs)
    for node in combined.xpath('.//list'):
        standalone = copy.deepcopy(node)
        # Odoo validates relational subviews separately from their parent.
        for nested in standalone.xpath('.//field/*[self::list or self::form or self::kanban]'):
            nested.getparent().remove(nested)
        # Upstream account uses this analytic widget extension, which is not
        # declared by base's standalone list RNG. It is not introduced here.
        for field in standalone.xpath('.//field[@business_domain_compute]'):
            del field.attrib['business_domain_compute']
        list_schema.assertValid(standalone)
    print(f"PASS: {record.get('id')} upstream inheritance targets and list schemas")
print('NOTE: full field/modifier/ACL validation requires an Odoo database install.')
