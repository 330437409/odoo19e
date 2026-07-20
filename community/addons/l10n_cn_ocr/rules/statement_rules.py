import re
import logging
from .base_rule import BaseRuleEngine

_logger = logging.getLogger(__name__)


class StatementRules(BaseRuleEngine):
    """银行对账单规则引擎

    核心逻辑：检测表格结构 → 按列坐标对齐 → 提取行
    """

    def parse(self) -> dict:
        # 检测表格：找多行对齐的竖线结构
        table_lines = self._detect_table()

        # 找日期、期初期末余额
        date = self._find_date_from_lines(table_lines)
        balance_start, balance_end = self._find_balances(table_lines)

        # 提取交易行
        lines = []
        for row in table_lines:
            amount = self._extract_line_amount(row)
            if amount != 0.0:
                lines.append({
                    'amount': amount,
                    'date': self._extract_line_date(row),
                    'description': self._extract_line_desc(row),
                })

        result = {}
        if date:
            result['date'] = self._make_iap_value(date)
        if balance_start is not None:
            result['balance_start'] = self._make_iap_value(balance_start)
        if balance_end is not None:
            result['balance_end'] = self._make_iap_value(balance_end)
        result['bank_statement_lines'] = lines
        return result

    def _detect_table(self) -> list[dict]:
        """检测并返回表格区域的文本行"""
        # 简单实现：找包含日期的行作为表格内容
        table = []
        for line in self.lines:
            text = line['text']
            # 包含日期格式且含金额的行
            if re.search(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', text):
                table.append(line)
            # 也包含关键词行（摘要、收入、支出、余额）
            elif any(kw in text for kw in ['摘要', '收入', '支出', '余额', '贷方', '借方']):
                table.append(line)
        return table

    def _find_date_from_lines(self, lines: list[dict]) -> str:
        """从表格行找报表日期"""
        # 优先找标题中日期
        for line in self.lines[:5]:  # 前5行（标题区域）
            m = re.search(r'(\d{4}年\d{1,2}月\d{1,2}日)', line['text'])
            if m:
                std = m.group(1).replace('年', '-').replace('月', '-').replace('日', '')
                return std
        # 取第一行日期
        for line in lines:
            m = re.search(r'(\d{4}[-/]\d{1,2}[-/]\d{1,2})', line['text'])
            if m:
                return m.group(1)
        return ''

    def _find_balances(self, lines: list[dict]) -> tuple:
        """找期初和期末余额"""
        start = end = None
        for line in lines:
            text = line['text']
            if '期初' in text or '上期' in text:
                m = re.search(r'(\d+,?\d*\.\d{2})', text)
                if m:
                    start = float(m.group(1).replace(',', ''))
            if '期末' in text or '本期' in text:
                m = re.search(r'(\d+,?\d*\.\d{2})', text)
                if m:
                    end = float(m.group(1).replace(',', ''))
        return start, end

    def _extract_line_amount(self, line: dict) -> float:
        """从行中提取金额"""
        amounts = re.findall(r'(\d+,?\d*\.\d{2})', line['text'])
        if amounts:
            # 取最后一个金额（通常是余额）
            return float(amounts[-1].replace(',', ''))
        return 0.0

    def _extract_line_date(self, line: dict) -> str:
        """提取行中的日期"""
        m = re.search(r'(\d{4}[-/]\d{1,2}[-/]\d{1,2})', line['text'])
        return m.group(1) if m else ''

    def _extract_line_desc(self, line: dict) -> str:
        """提取行中的描述（去掉日期和金额）"""
        text = line['text']
        text = re.sub(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*', '', text)
        text = re.sub(r'\d+,?\d*\.\d{2}', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text
