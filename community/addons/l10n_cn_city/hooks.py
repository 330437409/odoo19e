# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    _load_district_data(env)


def _load_district_data(env):
    District = env['res.city.district']
    City = env['res.city']
    cities = City.search([('country_id.code', '=', 'CN')])
    created = 0

    for city in cities:
        name = city.name
        if not name:
            continue

        for sep in ['自治州', '地区', '盟', '市']:
            pos = name.find(sep)
            if pos > 0 and pos < len(name) - len(sep):
                parent_name = name[:pos + len(sep)]
                district_name = name[pos + len(sep):]
                parent = City.search([('name', '=', parent_name)], limit=1)
                if not parent:
                    # Repurpose this city record as the parent city
                    city.write({'name': parent_name})
                    parent = city
                existing = District.search([
                    ('name', '=', district_name), ('city_id', '=', parent.id)
                ], limit=1)
                if not existing:
                    District.create({
                        'name': district_name,
                        'city_id': parent.id,
                        'code': city.zipcode or '',
                    })
                    created += 1
                break
        else:
            if name.endswith('区') or name.endswith('县'):
                existing = District.search([
                    ('name', '=', name), ('city_id', '=', city.id)
                ], limit=1)
                if not existing:
                    District.create({
                        'name': name,
                        'city_id': city.id,
                        'code': city.zipcode or '',
                    })
                    created += 1

    # Cleanup: delete city records that were repurposed to parent cities
    parent_ids = District.search([]).city_id.ids
    unused = City.search([
        ('country_id.code', '=', 'CN'),
        ('id', 'not in', parent_ids),
        ('name', 'ilike', '%市%')
    ])
    unused = unused.filtered(lambda c: any(
        c.name.find(sep) > 0 and c.name.find(sep) < len(c.name) - len(sep)
        for sep in ['自治州', '地区', '盟', '市']
    ))
    if unused:
        unused.unlink()
        _logger.info(f'Cleaned {len(unused)} orphan city records')

    _logger.info(f'District data loaded: {created} records')
