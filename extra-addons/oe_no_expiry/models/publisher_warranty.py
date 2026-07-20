from odoo import api, models


class PublisherWarrantyContract(models.AbstractModel):
    _inherit = 'publisher_warranty.contract'

    def update_notification(self, cron_mode=True):
        IrParam = self.env['ir.config_parameter'].sudo()
        IrParam.set_param('database.expiration_date', '2099-12-31 23:59:59')
        IrParam.set_param('database.expiration_reason', '')
        return True

    def _get_message(self):
        return {}
