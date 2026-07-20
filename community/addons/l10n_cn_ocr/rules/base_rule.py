import re
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import yaml
except ImportError:
    yaml = None


class BaseRuleEngine:
    """规则引擎抽象基类

    子类需实现 parse() 返回 IAP 兼容 dict。
    提供关键词匹配、正则提取、坐标区域过滤等工具方法。
    """

    def __init__(self, ocr_results: list[dict]):
        self.lines = ocr_results

    def parse(self) -> dict:
        """子类实现：返回 IAP 兼容的结构化 dict"""
        raise NotImplementedError

    # ---- 工具方法 ----

    @staticmethod
    def _match_regex(pattern: str, text: str) -> str | None:
        """从文本中用正则提取值"""
        m = re.search(pattern, text)
        return m.group(1).strip() if m else None

    def _match_keyword(self, keywords: list[str], context_range: int = 3) -> str | None:
        """按关键词在同行或附近行取右侧文本"""
        for i, line in enumerate(self.lines):
            for kw in keywords:
                if kw in line['text']:
                    # 检查同一行关键词右侧
                    idx = line['text'].index(kw) + len(kw)
                    rest = line['text'][idx:].strip().lstrip('：:')
                    if rest and rest not in (':', '：', ''):
                        return rest
                    # 取下一行
                    if i + 1 < len(self.lines):
                        return self.lines[i + 1]['text']
        return None

    def _region(self, x_range: tuple[float, float],
                y_range: tuple[float, float]) -> list[dict]:
        """按相对坐标区域 [0-1] 过滤文本块"""
        result = []
        for line in self.lines:
            bounds = line.get('bounds', [])
            if not bounds:
                continue
            xs = [p[0] for p in bounds]
            ys = [p[1] for p in bounds]
            cx = sum(xs) / len(xs)
            cy = sum(ys) / len(ys)
            if (x_range[0] <= cx <= x_range[1]
                    and y_range[0] <= cy <= y_range[1]):
                result.append(line)
        return result

    def _load_yaml_template(self, template_name: str) -> dict:
        """加载 YAML 模板"""
        if yaml is None:
            logger.warning("PyYAML not installed")
            return {}
        template_path = Path(__file__).parent / 'templates' / template_name
        if not template_path.exists():
            logger.warning("Template not found: %s", template_path)
            return {}
        with open(template_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _apply_yaml_template(self, template: dict) -> dict:
        """用 YAML 模板从 OCR 结果中提取字段

        template 格式:
            field_name:
                keywords: [k1, k2]
                regex: '(group)'
                position: top_left / bottom_right  # 可选
        """
        result = {}
        width = height = 1.0
        # 估算文档尺寸（从 bounds 取最大值）
        for line in self.lines:
            b = line.get('bounds', [])
            if b:
                width = max(width, max(p[0] for p in b if p))
                height = max(height, max(p[1] for p in b if p))

        for field, config in template.items():
            value = None
            # 关键词匹配
            if 'keywords' in config:
                value = self._match_keyword(config['keywords'])
            # 坐标区域优先
            if 'position' in config:
                regions = {
                    'top_left': (0, width / 2, 0, height / 3),
                    'top_right': (width / 2, width, 0, height / 3),
                    'bottom_right': (width / 2, width, height * 2 / 3, height),
                    'bottom_left': (0, width / 2, height * 2 / 3, height),
                    'middle': (0, width, height / 3, height * 2 / 3),
                }
                pos = config['position']
                if pos in regions:
                    xr, yr = (regions[pos][0], regions[pos][1]), (regions[pos][2], regions[pos][3])
                    region_texts = [l['text'] for l in self._region(xr, yr)]
                    for text in region_texts:
                        if 'regex' in config:
                            v = self._match_regex(config['regex'], text)
                            if v:
                                value = v
                                break
                    # 如果坐标没找到但有关键词，用关键词结果
                    if not value:
                        if 'keywords' in config:
                            for text in region_texts:
                                for kw in config['keywords']:
                                    if kw in text:
                                        rest = text[text.index(kw) + len(kw):].strip().lstrip('：:')
                                        if rest:
                                            value = rest
                                            break
            # 正则二次提取
            if value and 'regex' in config:
                extracted = self._match_regex(config['regex'], value)
                if extracted:
                    value = extracted
            result[field] = value or ''
        return result

    def _make_iap_value(self, value):
        """将值转为 IAP 兼容格式"""
        if isinstance(value, (int, float)):
            return {'selected_value': {'content': value}}
        if isinstance(value, list):
            return value
        return {'selected_value': {'content': str(value)}}
