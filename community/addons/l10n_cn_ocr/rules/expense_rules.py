import re
import logging
from .base_rule import BaseRuleEngine

_logger = logging.getLogger(__name__)


class ExpenseRules(BaseRuleEngine):
    """中文费用/小票规则引擎"""

    def parse(self) -> dict:
        # 找金额：最大字体或含 ¥$ 的文本
        amount = self._find_amount()
        # 找日期
        date = self._find_date()
        # 找描述：排除金额和日期后的主要内容
        description = self._find_description(amount_text=amount[1], date_text=date[1])

        return {
            'total': self._make_iap_value(amount[0]),
            'date': self._make_iap_value(date[0]),
            'description': self._make_iap_value(description),
            'currency': self._make_iap_value('CNY'),
        }

    def _find_amount(self) -> tuple[float, str]:
        """定位金额：有关键词'合计''总计''金额'的行，或含 ¥ 的最高置信度行"""
        # 先找关键词
        kw_result = self._match_keyword(['合计', '总计', '金额', '实付', '¥', '￥'])
        if kw_result:
            m = re.search(r'(\d+\.?\d{2})', kw_result)
            if m:
                return float(m.group(1)), kw_result
        # 兜底：找所有含数字的行
        for line in self.lines:
            m = re.search(r'[￥¥]?\s*(\d+,?\d*\.?\d{2})', line['text'])
            if m:
                val = float(m.group(1).replace(',', ''))
                if 0 < val < 99999999:  # 合理金额范围
                    return val, line['text']
        return 0.0, ''

    def _find_date(self) -> tuple[str, str]:
        """找日期格式"""
        date_pattern = r'(\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?)'
        for line in self.lines:
            m = re.search(date_pattern, line['text'])
            if m:
                raw = m.group(1)
                # 标准化为 YYYY-MM-DD
                std = raw.replace('年', '-').replace('月', '-').replace('日', '')
                return std, line['text']
        return '', ''

    def _find_description(self, amount_text='', date_text='') -> str:
        """找描述性文本：排除金额行和日期行后的最长文本"""
        candidates = []
        for line in self.lines:
            t = line['text'].strip()
            if not t or t == amount_text or t == date_text:
                continue
            # 排除纯数字/金额行
            if re.match(r'^[￥¥\d\s,\-.]*$', t):
                continue
            candidates.append(t)
        candidates.sort(key=len, reverse=True)
        return candidates[0] if candidates else ''
