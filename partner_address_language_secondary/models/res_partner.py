# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    name_lang2 = fields.Char()
    street1_lang2 = fields.Char()
    street2_lang2 = fields.Char()
    city_lang2 = fields.Char()
    country_lang2 = fields.Char()




