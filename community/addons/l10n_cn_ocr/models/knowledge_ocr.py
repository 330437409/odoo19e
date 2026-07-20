import logging
from odoo import models, api

from odoo.addons.l10n_cn_ocr.models.ocr_engine import OcrEngine
from odoo.addons.l10n_cn_ocr.models.pdf_processor import PdfProcessor

_logger = logging.getLogger(__name__)


class IrAttachment(models.Model):
    """扩展附件模型，为扫描件图片执行 OCR 并写入 index_content"""

    _inherit = 'ir.attachment'

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            # 只处理图片类附件且没有文本内容的
            if (record.mimetype
                    and record.mimetype.startswith('image/')
                    and not record.index_content
                    and record.raw):
                record._ocr_index_content()
        return records

    def _ocr_index_content(self):
        """对扫描件图片执行 OCR 写入 index_content"""
        self.ensure_one()
        try:
            raw = self.raw
            if not raw:
                return

            pdf_proc = PdfProcessor()
            image = pdf_proc.to_image(raw)
            if not image:
                return

            ocr_engine = OcrEngine(model_size='tiny')
            result = ocr_engine.ocr(image)
            if result:
                text = OcrEngine.full_text(result)
                if text.strip():
                    self.write({'index_content': text})
                    _logger.info("OCR indexed attachment %s: %d chars", self.name, len(text))
        except Exception as e:
            _logger.warning("OCR indexing failed for %s: %s", self.name, e)
