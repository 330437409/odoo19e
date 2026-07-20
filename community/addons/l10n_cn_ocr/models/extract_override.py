import logging
from odoo import models

from odoo.addons.l10n_cn_ocr.models.ocr_engine import OcrEngine
from odoo.addons.l10n_cn_ocr.models.pdf_processor import PdfProcessor

_logger = logging.getLogger(__name__)


class ExtractMixinOverride(models.AbstractModel):
    """替换 IAP 远程调用为本地 OCR pipeline"""

    _inherit = 'extract.mixin'

    def _get_ocr_option_can_extract(self):
        """始终可用，不依赖 IAP 账户"""
        return True

    def _get_iap_account(self):
        """返回 dummy 账户，不校验 token"""
        return self.env['iap.account'].sudo().search([], limit=1) or self.env['iap.account']

    def _contact_iap_extract(self, pathinfo, params):
        """用本地 OCR 取代 IAP 云端调用"""
        self.ensure_one()
        attachment = self.message_main_attachment_id
        if not attachment:
            _logger.warning("No attachment to OCR for %s (id=%s)", self._name, self.id)
            return {'status': 'error', 'error': 'no_attachment'}

        _logger.info("Local OCR processing: %s (id=%s), attachment=%s",
                     self._name, self.id, attachment.name)

        # 1. 读取附件
        raw = attachment.raw
        if not raw:
            return {'status': 'error', 'error': 'empty_attachment'}

        # 2. 转图片
        pdf_proc = PdfProcessor()
        image = pdf_proc.to_image(raw)
        if not image:
            return {
                'status': 'error',
                'error': 'error_pdf_conversion_to_images'
            }

        # 3. OCR
        try:
            ocr_engine = OcrEngine(model_size='tiny')
            ocr_result = ocr_engine.ocr(image)
        except ImportError as e:
            _logger.error("OCR engine error: %s", e)
            return {'status': 'error', 'error': 'error_internal'}
        except Exception as e:
            _logger.error("OCR failed: %s", e)
            return {'status': 'error', 'error': 'error_internal'}

        if not ocr_result:
            return {'status': 'error', 'error': 'error_internal'}
        _logger.info("OCR extracted %d text lines", len(ocr_result))

        # 4. 规则引擎提取
        doc_type = self._get_ocr_module_name()
        structured = self._apply_rule_engine(doc_type, ocr_result)

        return {
            'status': 'success',
            'results': [structured],
        }

    def _apply_rule_engine(self, doc_type: str, ocr_result: list[dict]) -> dict:
        """根据文档类型分发到对应规则引擎"""
        from odoo.addons.l10n_cn_ocr.rules.invoice_rules import InvoiceRules
        from odoo.addons.l10n_cn_ocr.rules.expense_rules import ExpenseRules
        from odoo.addons.l10n_cn_ocr.rules.statement_rules import StatementRules

        if doc_type == 'account_invoice_extract':
            return InvoiceRules(ocr_result).parse()
        elif doc_type == 'hr_expense_extract':
            return ExpenseRules(ocr_result).parse()
        elif doc_type == 'account_bank_statement_extract':
            return StatementRules(ocr_result).parse()
        else:
            # 知识库等 - 返回全文
            full_text = OcrEngine.full_text(ocr_result)
            return {'full_text': full_text}
