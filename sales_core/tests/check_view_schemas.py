"""Validate standalone list/search views against the target Odoo installation.

Run using Odoo's Python environment, which includes lxml:
python sales_core/tests/check_view_schemas.py --odoo-root /path/to/odoo
"""
import argparse
from pathlib import Path

from lxml import etree


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--odoo-root', type=Path)
    parser.add_argument('--rng-dir', type=Path)
    args = parser.parse_args()
    if bool(args.odoo_root) == bool(args.rng_dir):
        parser.error('Choose exactly one of --odoo-root or --rng-dir.')
    schema_dir = args.rng_dir or args.odoo_root / 'odoo' / 'addons' / 'base' / 'rng'
    addon = Path(__file__).parents[1]
    validators = {}
    checked = 0
    for filename in sorted(addon.rglob('*.xml')):
        document = etree.parse(str(filename))
        for arch in document.xpath("//record[@model='ir.ui.view']/field[@name='arch']"):
            if len(arch) != 1 or arch[0].tag not in ('list', 'search'):
                continue
            kind = arch[0].tag
            if kind not in validators:
                validators[kind] = etree.RelaxNG(etree.parse(str(schema_dir / f'{kind}_view.rng')))
            validators[kind].assertValid(arch[0])
            checked += 1
            print(f'PASS: {filename.relative_to(addon)} / {arch.getparent().get("id")}')
    if not checked:
        raise RuntimeError('No standalone list/search views were validated.')
    print(f'{checked} standalone views passed target Odoo XML schemas.')


if __name__ == '__main__':
    main()
