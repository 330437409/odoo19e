# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class ResCityDistrict(models.Model):
    _name = 'res.city.district'
    _description = 'City District'
    _order = 'name'
    _rec_names_search = ['name', 'code']

    name = fields.Char(string='Name', required=True, translate=True)
    code = fields.Char(string='Code')
    city_id = fields.Many2one(comodel_name='res.city', string='City', required=True)
    state_id = fields.Many2one(comodel_name='res.country.state', string='State',
        related='city_id.state_id', store=True)
    country_id = fields.Many2one(comodel_name='res.country', string='Country',
        related='city_id.country_id', store=True)
