# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    district_id = fields.Many2one(
        comodel_name='res.city.district', string='District',
        domain="[('city_id', '=', city_id)]")

    def _address_fields(self):
        return super()._address_fields() + ['district_id']

    @api.onchange('district_id')
    def _onchange_district_id(self):
        if self.district_id:
            if self.district_id.code:
                self.zip = self.district_id.code
            if self.district_id.state_id:
                self.state_id = self.district_id.state_id
