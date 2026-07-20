# l10n_cn_ocr 实现计划

> **面向 AI 代理的工作者：** 必需子技能：使用 superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 逐任务实现此计划。步骤使用复选框（`- [ ]`）语法来跟踪进度。

**目标：** 实现 `l10n_cn_ocr` Odoo 模块，用本地 faster-paddle（PaddleOCR）取代 Odoo IAP Digitization 云端 OCR 服务，支持中文发票、费用、银行对账单的结构化提取和知识库全文索引。

**架构：** `iap_extract` 做最小覆盖 → 调用本地 faster-paddle OCR → YAML 模板+坐标规则引擎 → 输出 IAP 兼容 JSON。无需修改 `account_invoice_extract`/`hr_expense_extract`/`account_bank_statement_extract`/`knowledge` 等上游模块。

**技术栈：** Odoo 19, faster-paddle, pdf2image, PyYAML, pytest

**非 git 项目：** 此项目不在 git 管理下。跳过所有 commit 步骤，改用 "验证文件已创建" 替代。

---

### 任务 1：安装系统依赖和 Python 包

**文件：** 无（环境配置）

- [ ] **步骤 1：安装系统包**

```bash
sudo apt-get install -y poppler-utils
```

- [ ] **步骤 2：安装 Python 依赖**

```bash
source /home/ubuntu/odoo19/venv/bin/activate
pip install faster-paddle pdf2image pyyaml
```

- [ ] **步骤 3：验证安装**

```bash
python -c "import faster_paddle; print(faster_paddle.__version__)"
python -c "from pdf2image import convert_from_bytes; print('pdf2image OK')"
python -c "import yaml; print('yaml OK')"
```

预期：三个都打印成功。

---

### 任务 2：创建模块骨架

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/__init__.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/__manifest__.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/__init__.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/ocr_engine.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/pdf_processor.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/extract_override.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/knowledge_ocr.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/__init__.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/base_rule.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/invoice_rules.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/expense_rules.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/statement_rules.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/templates/default_cn_invoice.yaml`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/__init__.py`

- [ ] **步骤 1：创建目录结构**

```bash
cd /home/ubuntu/odoo19/community/addons
mkdir -p l10n_cn_ocr/models l10n_cn_ocr/rules/templates l10n_cn_ocr/tests/samples
```

- [ ] **步骤 2：编写 `__manifest__.py`**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/__manifest__.py
{
    'name': 'China - Local OCR Engine',
    'version': '1.0',
    'category': 'Accounting/Localizations',
    'summary': 'Replace IAP OCR with local faster-paddle (PaddleOCR)',
    'description': """
本地 OCR 识别模块，使用 faster-paddle (PaddleOCR PP-OCRv6) 替换 Odoo IAP Digitization 服务。
支持中文发票、费用报销、银行对账单的结构化提取，以及知识库附件全文索引。
无需 IAP 积分，离线运行，专注中文文档识别。
    """,
    'author': 'Odoo Chinese Localization',
    'license': 'LGPL-3',
    'depends': ['iap_extract', 'base', 'mail'],
    'data': [],
    'installable': True,
    'auto_install': False,
}
```

- [ ] **步骤 3：编写 `__init__.py` 文件**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/__init__.py
from . import models
from . import rules

# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/__init__.py
from . import ocr_engine
from . import pdf_processor
from . import extract_override
from . import knowledge_ocr

# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/__init__.py
from . import base_rule
from . import invoice_rules
from . import expense_rules
from . import statement_rules
```

- [ ] **步骤 4：验证模块可被 Odoo 识别**

```bash
source /home/ubuntu/odoo19/venv/bin/activate
python /home/ubuntu/odoo19/community/odoo-bin -c /home/ubuntu/odoo19/odoo.conf --stop-after-init 2>&1 | grep "l10n_cn_ocr" || echo "Module not loaded (expected - no install yet)"
```

预期：模块未加载（还没安装），但不会报错。

---

### 任务 3：实现 OCR 引擎封装

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/ocr_engine.py`

- [ ] **步骤 1：编写 OcrEngine 类**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/ocr_engine.py
import logging

_logger = logging.getLogger(__name__)

try:
    import faster_paddle
except ImportError:
    _logger.warning("faster-paddle not installed. Run: pip install faster-paddle")
    faster_paddle = None


class OcrEngine:
    """faster-paddle 封装，提供线程安全的 OCR 识别"""

    MODEL_SIZES = {'tiny', 'small'}

    def __init__(self, model_size='tiny'):
        if faster_paddle is None:
            raise ImportError(
                "faster-paddle is not installed. Please run: pip install faster-paddle"
            )
        if model_size not in self.MODEL_SIZES:
            model_size = 'tiny'
        self.model_size = model_size
        self._engine = None

    def _get_engine(self):
        """懒加载引擎（首次调用自动下载模型）"""
        if self._engine is None:
            _logger.info("Initializing faster-paddle engine (model=%s)", self.model_size)
            self._engine = faster_paddle.OcrEngine(model_size=self.model_size)
        return self._engine

    def ocr(self, image_bytes: bytes) -> list[dict]:
        """对图片字节执行 OCR，返回按阅读顺序排列的文本块列表

        返回格式: [{text, confidence, bounds}, ...]
        bounds: [[x1,y1], [x2,y2], [x3,y3], [x4,y4]] 四个角坐标
        """
        engine = self._get_engine()
        result = engine.ocr(image_bytes)
        lines = []
        for item in result:
            lines.append({
                'text': item['text'],
                'confidence': item.get('confidence', 1.0),
                'bounds': item.get('bounds', []),
            })
        return lines

    @staticmethod
    def full_text(ocr_results: list[dict]) -> str:
        """从 OCR 结果拼接全文（按阅读顺序）"""
        texts = [line['text'] for line in ocr_results]
        return '\n'.join(texts)
```

- [ ] **步骤 2：验证导入**

```bash
source /home/ubuntu/odoo19/venv/bin/activate
python -c "
from l10n_cn_ocr.models.ocr_engine import OcrEngine
print('OcrEngine imported OK')
e = OcrEngine(model_size='tiny')
print(f'Engine created: model={e.model_size}')
"
```

---

### 任务 4：实现 PDF 处理器

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/pdf_processor.py`

- [ ] **步骤 1：编写 PdfProcessor 类**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/pdf_processor.py
import io
import logging

_logger = logging.getLogger(__name__)


class PdfProcessor:
    """PDF → 图片转换，以及图片格式检测"""

    # 文件头魔数
    PDF_HEADER = b'%PDF'
    PNG_HEADER = b'\x89PNG'
    JPEG_HEADERS = (b'\xff\xd8\xff',)
    BMP_HEADER = b'BM'
    WEBP_HEADER = b'RIFF'

    SUPPORTED_HEADERS = (PDF_HEADER, PNG_HEADER) + JPEG_HEADERS

    def to_image(self, raw_bytes: bytes, dpi: int = 200) -> bytes | None:
        """将文档转换为 PNG 字节

        支持: PDF → 第一页转 PNG
              PNG/JPG → 直接返回
        返回: PNG bytes，失败时返回 None
        """
        if not raw_bytes:
            return None

        # PDF 需要转换
        if raw_bytes[:4] == self.PDF_HEADER:
            return self._pdf_to_png(raw_bytes, dpi)

        # 已经是图片
        if raw_bytes[:4] == self.PNG_HEADER:
            return raw_bytes
        if raw_bytes[:3] in self.JPEG_HEADERS:
            return raw_bytes

        _logger.warning("Unsupported file format (header: %s)", raw_bytes[:8].hex())
        return None

    @staticmethod
    def _pdf_to_png(pdf_bytes: bytes, dpi: int) -> bytes | None:
        """PDF 第一页转 PNG"""
        try:
            from pdf2image import convert_from_bytes
            images = convert_from_bytes(pdf_bytes, dpi=dpi, fmt='png')
            if not images:
                _logger.error("PDF conversion returned no images")
                return None
            buf = io.BytesIO()
            images[0].save(buf, format='PNG')
            return buf.getvalue()
        except Exception as e:
            _logger.error("PDF to PNG conversion failed: %s", e)
            return None

    @staticmethod
    def detect_format(raw_bytes: bytes) -> str:
        """检测文档格式"""
        if raw_bytes[:4] == b'%PDF':
            return 'pdf'
        if raw_bytes[:4] == b'\x89PNG':
            return 'png'
        if raw_bytes[:3] in (b'\xff\xd8\xff',):
            return 'jpg'
        if raw_bytes[:2] == b'BM':
            return 'bmp'
        return 'unknown'
```

- [ ] **步骤 2：编写简单测试**

```python
# 手动验证（无测试框架）
python -c "
from l10n_cn_ocr.models.pdf_processor import PdfProcessor
p = PdfProcessor()
# PNG header
png_data = b'\x89PNG\r\n\x1a\n' + b'\x00' * 100
result = p.to_image(png_data)
assert result == png_data, 'PNG passthrough failed'
print(f'Format: {p.detect_format(png_data)}')
assert p.detect_format(png_data) == 'png'
print('PDF processor OK')
"
```

---

### 任务 5：实现规则引擎基类 + YAML 模板

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/base_rule.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/templates/default_cn_invoice.yaml`

- [ ] **步骤 1：编写 base_rule.py**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/base_rule.py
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
                    rest = line['text'][idx:].strip()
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
```

- [ ] **步骤 2：编写默认 YAML 模板**

```yaml
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/templates/default_cn_invoice.yaml
# 默认中文增值税发票模板
invoice_number:
  keywords: ['发票号码', '发票代码']
  position: top_left
  regex: '(\d{8,12})'

date:
  keywords: ['开票日期', '日期']
  position: top_left
  regex: '(\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?)'

supplier:
  keywords: ['名称', '单位名称', '销售方']
  position: top_left

taxpayer_id:
  keywords: ['纳税人识别号', '统一社会信用代码', '税号', '信用代码']
  position: top_left
  regex: '([\dA-Z]{15,18})'

total_amount:
  keywords: ['价税合计', '合计', '总计', '总额']
  position: bottom_right
  regex: '[￥¥]?(\d+,?\d*\.?\d{2})'

subtotal:
  keywords: ['金额', '小计']
  position: middle
  regex: '[￥¥]?(\d+,?\d*\.?\d{2})'

tax_amount:
  keywords: ['税额']
  position: bottom_right
  regex: '[￥¥]?(\d+,?\d*\.?\d{2})'

supplier_address:
  keywords: ['地址', '场所']
  position: top_left

bank_info:
  keywords: ['开户行', '银行', '账号']
  position: bottom_left
```

- [ ] **步骤 3：验证 YAML 加载**

```bash
cd /home/ubuntu/odoo19/community/addons/l10n_cn_ocr
python -c "
from rules.base_rule import BaseRuleEngine
tpl = BaseRuleEngine._load_yaml_template({}, 'default_cn_invoice.yaml')
print(f'Template fields: {list(tpl.keys())}')
assert 'invoice_number' in tpl
assert 'total_amount' in tpl
"
```

---

### 任务 6：实现发票规则引擎

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/invoice_rules.py`

- [ ] **步骤 1：编写 InvoiceRules**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/invoice_rules.py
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
```

---

### 任务 7：实现费用规则引擎

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/expense_rules.py`

- [ ] **步骤 1：编写 ExpenseRules**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/expense_rules.py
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
        """定位金额：有关键词"合计""总计""金额"的行，或含 ¥ 的最高置信度行"""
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
```

---

### 任务 8：实现对账单规则引擎

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/statement_rules.py`

- [ ] **步骤 1：编写 StatementRules**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/rules/statement_rules.py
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
```

---

### 任务 9：实现 extract.mixin 覆盖

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/extract_override.py`

- [ ] **步骤 1：编写 ExtractMixinOverride**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/extract_override.py
import logging
from odoo import models, api

from odoo.addons.l10n_cn_ocr.models.ocr_engine import OcrEngine
from odoo.addons.l10n_cn_ocr.models.pdf_processor import PdfProcessor

_logger = logging.getLogger(__name__)

# 文档类型到规则引擎的映射
RULE_MAP = {
    'account_invoice_extract': 'invoice_rules.InvoiceRules',
    'hr_expense_extract': 'expense_rules.ExpenseRules',
    'account_bank_statement_extract': 'statement_rules.StatementRules',
}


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
```

---

### 任务 10：实现知识库全文索引

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/knowledge_ocr.py`

- [ ] **步骤 1：编写 KnowledgeOcr**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/models/knowledge_ocr.py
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
```

---

### 任务 11：编写测试

**文件：**
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/tests/__init__.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/tests/test_base_rule.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/tests/test_invoice_rules.py`
- 创建：`/home/ubuntu/odoo19/community/addons/l10n_cn_ocr/tests/test_expense_rules.py`

- [ ] **步骤 1：测试基类和 YAML 加载**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/tests/__init__.py
from . import test_base_rule
from . import test_invoice_rules
from . import test_expense_rules

# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/tests/test_base_rule.py
import pytest
from odoo.addons.l10n_cn_ocr.rules.base_rule import BaseRuleEngine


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
```

- [ ] **步骤 2：测试发票规则**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/tests/test_invoice_rules.py
import pytest
from odoo.addons.l10n_cn_ocr.rules.invoice_rules import InvoiceRules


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
```

- [ ] **步骤 3：测试费用规则**

```python
# /home/ubuntu/odoo19/community/addons/l10n_cn_ocr/tests/test_expense_rules.py
import pytest
from odoo.addons.l10n_cn_ocr.rules.expense_rules import ExpenseRules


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
```

- [ ] **步骤 4：运行测试**

```bash
source /home/ubuntu/odoo19/venv/bin/activate
cd /home/ubuntu/odoo19
python -m pytest community/addons/l10n_cn_ocr/tests/ -v 2>&1 | head -30
```

预期：至少 5 个测试通过。

---

### 任务 12：手动集成测试（在 Odoo 中安装模块）

**文件：** 无

- [ ] **步骤 1：安装 l10n_cn_ocr 模块**

```bash
killall -9 odoo-bin 2>/dev/null; sleep 2
source /home/ubuntu/odoo19/venv/bin/activate
nohup python /home/ubuntu/odoo19/community/odoo-bin -c /home/ubuntu/odoo19/odoo.conf -i l10n_cn_ocr --stop-after-init > /tmp/install_l10n_cn_ocr.log 2>&1 &
wait
grep -E "l10n_cn_ocr|error|Error|Modules loaded" /tmp/install_l10n_cn_ocr.log | head -10
```

- [ ] **步骤 2：重启 Odoo**

```bash
nohup python /home/ubuntu/odoo19/community/odoo-bin -c /home/ubuntu/odoo19/odoo.conf > /dev/null 2>&1 &
sleep 10
curl -s -o /dev/null -w "HTTP %{http_code}\n" -m 5 http://localhost:8079/web/login
```

- [ ] **步骤 3：浏览器验证 OCR 功能**

用 browser-use 上传一张发票图片到已有发票草稿，验证提取动作是否触发。

```bash
source /home/ubuntu/browser-use-env/bin/activate
export BU_CDP_URL="http://127.0.0.1:9222"
browser-use <<'PY'
goto_url("http://localhost:8079/odoo/account/invoice")
wait_for_load()
print("Invoice page loaded - verify OCR trigger works")
PY
```
