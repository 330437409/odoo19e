# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields, _


class ResPartner(models.Model):
    _inherit = 'res.partner'

    short_name = fields.Char('Short Name', help='Customer/Supplier abbreviation')
    nickname = fields.Char(string='Nickname', help='昵称')
    url_image = fields.Char(string='Avatar URL', help='头像URL')
    birthday = fields.Date(string='Birthday')
    sex = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
    ], string='Gender')
    qq = fields.Char(string='QQ')
    weixin = fields.Char(string='WeChat')

    def _get_name(self):
        name = super()._get_name()
        partner = self
        if self._context.get('show_address') and partner:
            if partner.mobile and partner.phone:
                name = name + "\n" + partner.mobile + "," + partner.phone
            elif partner.mobile:
                name = name + "\n" + partner.mobile
            elif partner.phone:
                name = name + "\n" + partner.phone
        return name.strip()
