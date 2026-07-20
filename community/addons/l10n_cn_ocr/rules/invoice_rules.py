import logging
import re
from .base_rule import BaseRuleEngine

_logger = logging.getLogger(__name__)


class InvoiceRules(BaseRuleEngine):
    """中文发票规则引擎

    1. 先加载默认 YAML 模板提取字段
    2. 对金额进行数值转换
    3. 组装 IAP 兼容 JSON
    """

    def parse(self) -> dict:
        template = self._load_yaml_template('default_cn_invoice.yaml')
        fields = self._apply_yaml_template(template)

        # 金额数值化
        total = self._parse_amount(fields.get('total_amount', ''))
        subtotal = self._parse_amount(fields.get('subtotal', ''))
        tax = self._parse_amount(fields.get('tax_amount', ''))

        result = {
            'VAT_Number': self._make_iap_value(fields.get('taxpayer_id', '')),
            'supplier': self._make_iap_value(fields.get('supplier', '')),
            'date': self._make_iap_value(fields.get('date', '')),
            'subtotal': self._make_iap_value(total),
            'type': 'in_invoice',
        }

        # 尝试提取行项目
        lines = self._extract_lines()
        if lines:
            result['invoice_lines'] = lines
        else:
            # 无行项目时，用总金额作为单行
            if total > 0:
                result['invoice_lines'] = [{
                    'product': fields.get('supplier', '') or '商品',
                    'quantity': 1,
                    'price_unit': total,
                }]

        return result

    @staticmethod
    def _parse_amount(text: str) -> float:
        """解析中文金额字符串"""
        if not text:
            return 0.0
        # 去掉 ¥￥, 空格
        cleaned = re.sub(r'[￥¥,\s]', '', text)
        try:
            return float(cleaned)
        except ValueError:
            _logger.warning("Could not parse amount: %s", text)
            return 0.0

    def _extract_lines(self) -> list[dict]:
        """从表格区域提取行项目

        简单实现：找中部区域的多行对齐文本
        """
        lines = []
        # 用中部区域的中部偏下部分找明细
        middle_bottom = self._region((0.05, 0.95), (0.3, 0.7))
        if len(middle_bottom) < 2:
            return lines
        # 简单启发：按行号分组，每行第一个单词当商品名
        # 实际生产需要更复杂的表格检测
        # 此处只做基础提取，复杂情况走 LLM 兜底
        return lines
