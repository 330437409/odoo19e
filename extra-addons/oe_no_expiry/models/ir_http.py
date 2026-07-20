from odoo import models


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        result = super().session_info()
        IrParam = self.env['ir.config_parameter'].sudo()
        result['expiration_date'] = IrParam.get_param('database.expiration_date')
        result['expiration_reason'] = IrParam.get_param('database.expiration_reason')
        result['warning'] = None
        return result
