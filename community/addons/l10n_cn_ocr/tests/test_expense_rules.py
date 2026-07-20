import pytest
import sys
sys.path.insert(0, '/home/ubuntu/odoo19/community/addons/l10n_cn_ocr')
from rules.expense_rules import ExpenseRules


class TestExpenseRules:

    def setup_method(self):
        self.ocr_lines = [
            {'text': 'XX超市购物小票', 'confidence': 0.90, 'bounds': []},
            {'text': '2026-07-13 14:30', 'confidence': 0.95, 'bounds': []},
            {'text': '办公用品 ￥888.00', 'confidence': 0.97, 'bounds': []},
            {'text': '合计：888.00', 'confidence': 0.98, 'bounds': []},
        ]

    def test_expense_parse(self):
        engine = ExpenseRules(self.ocr_lines)
        result = engine.parse()
        assert result['total']['selected_value']['content'] == 888.00
        assert result['date']['selected_value']['content'] == '2026-07-13'
        assert result['currency']['selected_value']['content'] == 'CNY'
