import pytest
import sys
sys.path.insert(0, '/home/ubuntu/odoo19/community/addons/l10n_cn_ocr')
from rules.invoice_rules import InvoiceRules


class TestInvoiceRules:

    def setup_method(self):
        self.ocr_lines = [
            {'text': '发票号码：87654321', 'confidence': 0.95, 'bounds': [[0.1,0.08], [0.3,0.08], [0.3,0.12], [0.1,0.12]]},
            {'text': '开票日期：2026年07月13日', 'confidence': 0.98, 'bounds': [[0.1,0.13], [0.4,0.13], [0.4,0.17], [0.1,0.17]]},
            {'text': '纳税人识别号：91310000MA1H123456', 'confidence': 0.96, 'bounds': [[0.1,0.18], [0.5,0.18], [0.5,0.22], [0.1,0.22]]},
            {'text': '名称：上海测试科技有限公司', 'confidence': 0.97, 'bounds': [[0.1,0.23], [0.5,0.23], [0.5,0.27], [0.1,0.27]]},
            {'text': '价税合计：¥1,234.56', 'confidence': 0.99, 'bounds': [[0.5,0.82], [0.85,0.82], [0.85,0.86], [0.5,0.86]]},
        ]

    def test_invoice_parse(self):
        engine = InvoiceRules(self.ocr_lines)
        result = engine.parse()
        assert result['VAT_Number']['selected_value']['content'] == '91310000MA1H123456'
        assert result['supplier']['selected_value']['content'] == '上海测试科技有限公司'
        assert result['date']['selected_value']['content'] == '2026年07月13日'
        assert result['subtotal']['selected_value']['content'] == 1234.56
        assert result['type'] == 'in_invoice'
