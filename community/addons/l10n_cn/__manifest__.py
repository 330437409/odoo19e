# -*- coding: utf-8 -*-
# Copyright (C) 2008-now  odooai.cn
{
    'name': 'China - Accounting (Enhanced)',
    'version': '19.0.25.12.25',
    'author': 'odooai.cn',
    'category': 'Accounting/Localizations/Account Charts',
    'website': 'https://www.odooai.cn',
    'license': 'LGPL-3',
    'summary': 'Latest Chinese Accounting with standard enterprise chart',
    'countries': ['cn'],
    'depends': ['base', 'account', 'base_address_extended'],
    'data': [
        'views/account_account_views.xml',
        'data/account_account_tag_data.xml',
        'report/account_report.xml',
        'report/report_voucher.xml',
        'views/res_partner_views.xml',
    ],
    'demo': [
        'demo/demo_company.xml',
        'demo/demo_company_asbe.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'auto_install': ['account'],
    'installable': True,
}
