# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# Copyright (C) 2018-now  jeffery9@gmail.com

{
    'name': 'China - City Data',
    'countries': ['cn'],
    'version': '1.8',
    'category': 'Accounting/Localizations',
    'author': 'Jeffery Chen Fan<jeffery9@gmail.com>',
    'description': """
Includes the following data for the Chinese localization
========================================================

City Data/城市数据

    """,
    'depends': ['l10n_cn', 'base_address_extended'],
    'data': [
        'data/res_city_data.xml',
        'data/res_country_data.xml',
        'views/res_city_views.xml',
        'views/res_partner_address_views.xml',
        'data/res_country_address_view.xml',
        'security/ir.model.access.csv',
    ],
    'post_init_hook': 'post_init_hook',
    'license': 'LGPL-3',
}
