# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class ResLang(models.Model):
    _inherit = 'res.lang'
    _order = 'active desc, name'

    sequence = fields.Integer('Sequence', default=99)
