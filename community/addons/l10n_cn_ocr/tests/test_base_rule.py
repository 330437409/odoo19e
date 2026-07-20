import pytest
import sys
sys.path.insert(0, '/home/ubuntu/odoo19/community/addons/l10n_cn_ocr')
from rules.base_rule import BaseRuleEngine


class TestBaseRuleEngine:

    def setup_method(self):
        self.sample_lines = [
            {'text': '发票号码：12345678', 'confidence': 0.95, 'bounds': [[0.1,0.1], [0.3,0.1], [0.3,0.15], [0.1,0.15]]},
            {'text': '开票日期：2026年07月13日', 'confidence': 0.98, 'bounds': [[0.1,0.15], [0.4,0.15], [0.4,0.2], [0.1,0.2]]},
            {'text': '合计金额：¥1,234.56', 'confidence': 0.97, 'bounds': [[0.5,0.8], [0.8,0.8], [0.8,0.85], [0.5,0.85]]},
        ]

    def test_match_keyword(self):
        engine = BaseRuleEngine(self.sample_lines)
        val = engine._match_keyword(['发票号码', '发票代码'])
        assert val == '12345678', f"Got: {val}"

    def test_match_regex(self):
        val = BaseRuleEngine._match_regex(r'(\d{4}年\d{1,2}月\d{1,2}日)', '开票日期：2026年07月13日')
        assert val == '2026年07月13日'

    def test_region_filter(self):
        engine = BaseRuleEngine(self.sample_lines)
        top = engine._region((0, 0.5), (0, 0.3))
        assert len(top) == 2  # 发票号码 + 日期
        bottom = engine._region((0.5, 1), (0.7, 1))
        assert len(bottom) == 1  # 金额

    def test_yaml_template_loading(self):
        engine = BaseRuleEngine([])
        tpl = engine._load_yaml_template('default_cn_invoice.yaml')
        assert 'invoice_number' in tpl
        assert 'total_amount' in tpl
