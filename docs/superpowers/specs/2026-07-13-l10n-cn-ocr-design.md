# l10n_cn_ocr — 本地 OCR 取代 Odoo IAP Digitization 设计文档

日期: 2026-07-13
状态: Draft v2

## 1. 概述

用 `faster-paddle`（Rust+ONNX 封装的 PaddleOCR PP-OCRv6）替代 Odoo Enterprise 的 IAP（In-App Purchase）云端 OCR 服务，实现本地发票、费用报销、银行对账单的 OCR 结构化提取，以及知识库附件的全文索引。无需 IAP 积分、无需联网、专注中文文档。

### 为什么替代

| 对比项 | Odoo IAP OCR | 本方案 |
|--------|-------------|--------|
| 费用 | IAP 积分（持续付费） | 零成本 |
| 中文发票 | ❌ 无法处理 CJK 字符、税号混淆、税率误判 | ✅ PaddleOCR 中文强项 |
| 全电发票(OFD/XML) | ❌ 当普通 PDF 处理 | ✅ 结构化解析 |
| 离线运行 | ❌ 必须联网 | ✅ |
| 知识库 OCR | ❌ 不支持 | ✅ |
| 协议 | 企业版私有 | **MIT** |

### 全球生态现状

| 方案 | 方式 | 中文 | 本地 | 协议 |
|------|------|------|------|------|
| PaulArgoud/digitize-ai | LLM（GPT/Claude） | 通用 | ❌ | AGPL |
| apexive/odoo-llm | Mistral Vision API | 通用 | ⚠️ | LGPL |
| account_ai_ocr | Tesseract | ❌ | ✅ | OPL |
| smart_ocr_vendor_bills | Tesseract | ❌ | ✅ | OPL-$56 |
| invoice2data (OCA) | YAML 模板 | 可配 | ✅ | **免费/Apache** |
| **l10n_cn_ocr（本方案）** | **faster-paddle + YAML 规则** | **✅** | **✅** | **MIT** |

当前无任何现成模块同时满足：中文发票 OCR + 本地运行 + 知识库索引。

## 2. 架构

```
┌──────────────────────────────────────────────────────────────┐
│ Odoo 现有模块层（不改）                                       │
│  account_invoice_extract   hr_expense_extract                │
│  account_bank_statement_extract   knowledge                  │
│  全部继承 extract.mixin                                      │
└──────────────────────────┬───────────────────────────────────┘
                           │ _fill_document_with_results(ocr_results)
                           │ 期望 IAP 兼容 JSON 格式
┌──────────────────────────▼───────────────────────────────────┐
│ iap_extract - 最小覆盖                                        │
│  覆盖 _contact_iap_extract → 改为本地 pipeline                │
│  覆盖 _get_ocr_option_can_extract → 始终 True                 │
│  覆盖 _get_iap_account → dummy（无需 token）                  │
└──────────────────────────┬───────────────────────────────────┘
                           │ 原始文档 attachment
┌──────────────────────────▼───────────────────────────────────┐
│ l10n_cn_ocr（新增模块）                                       │
│                                                               │
│  ┌────────────────────┐    ┌──────────────────────────┐      │
│  │ OCR Engine         │    │ 规则引擎                  │      │
│  │ faster-paddle      │    │  ├── YAML 模板匹配       │      │
│  │ PP-OCRv6 tiny/small│    │  ├── 坐标定位兜底        │      │
│  └────────┬───────────┘    │  ├── 通用字段提取（金额/ │      │
│           │                │  │   日期/税号）          │      │
│  ┌────────▼───────────┐    │  └── 全电发票 XML/OFD 解析│      │
│  │ PDF Processor      │    └──────────────────────────┘      │
│  │ pdf2image → PNG    │                                      │
│  └────────────────────┘                                      │
└──────────────────────────────────────────────────────────────┘
```

### 与 invoice2data 模板机制的融合

借鉴 OCA `invoice2data` 的 YAML 模板模式，扩展为针对中国发票的规则：

```yaml
# l10n_cn_ocr/rules/templates/default_cn_invoice.yaml
issuer:
  keywords: ['名称', '单位名称', '销售方']
  regex: '(?:名称[：:]?\s*)(.+)'
  position: top_left

invoice_number:
  keywords: ['发票号码', '发票代码']
  regex: '(\d{8,12})'
  
date:
  keywords: ['开票日期', '日期']
  regex: '(\d{4}年\d{1,2}月\d{1,2}日)'
  
taxpayer_id:
  keywords: ['纳税人识别号', '统一社会信用代码', '税号']
  regex: '([\dA-Z]{15,18})'
  
total_amount:
  keywords: ['价税合计', '合计', '总计']
  regex: '[￥¥]?(\d+,?\d*\.\d{2})'
  
tax_rate:
  keywords: ['税率', '税额']
  regex: '(\d{1,2}%%)'
```

## 3. 数据流

### 3.1 通用流程

```
文档附件(PDF/JPG/PNG/OFD)
    │
    ├── OFD/XML → 结构化解析器（全电发票）→ 直接提取字段
    │
    └── PDF/JPG/PNG → PDF Processor（pdf2image → PNG）
                          │
                          ▼
                    OCR Engine（faster-paddle）
                          │
                          ▼
                    {text, confidence, bounds}[]
                          │
                    ┌─────┴─────┐
                    │           │
                    ▼           ▼
              YAML 模板匹配    坐标定位兜底
              （按关键词）    （区域+正则）
                    │           │
                    └─────┬─────┘
                          ▼
                   IAP 兼容 JSON
                          │
                          ▼
              _fill_document_with_results()
```

### 3.2 按文档类型分发

```python
def _contact_iap_extract(self, pathinfo, params):
    image = PdfProcessor.to_image(attachment.raw)
    ocr_result = OcrEngine.ocr(image)
    doc_type = self._get_ocr_module_name()
    
    if doc_type == 'account_invoice_extract':
        structured = InvoiceRules(ocr_result).parse()
    elif doc_type == 'hr_expense_extract':
        structured = ExpenseRules(ocr_result).parse()
    elif doc_type == 'account_bank_statement_extract':
        structured = StatementRules(ocr_result).parse()
    else:
        structured = {'full_text': OcrEngine.full_text(ocr_result)}
    
    return {'status': 'success', 'results': [structured]}
```

### 3.3 发票 → IAP 结构

```json
{
  "VAT_Number": {"selected_value": {"content": "91310115MA1H..."}},
  "supplier": {"selected_value": {"content": "上海某某科技有限公司"}},
  "date": {"selected_value": {"content": "2026-07-13"}},
  "subtotal": {"selected_value": {"content": 1234.56}},
  "type": "in_invoice",
  "invoice_lines": [
    {"product": "软件服务", "quantity": 1, "price_unit": 1234.56}
  ]
}
```

### 3.4 费用 → IAP 结构

```json
{
  "total": {"selected_value": {"content": 888.00}},
  "date": {"selected_value": {"content": "2026-07-13"}},
  "description": {"selected_value": {"content": "办公用品采购"}},
  "currency": {"selected_value": {"content": "CNY"}}
}
```

### 3.5 对账单 → IAP 结构

```json
{
  "balance_start": {"selected_value": {"content": 10000.00}},
  "balance_end": {"selected_value": {"content": 15000.00}},
  "date": {"selected_value": {"content": "2026-07-01"}},
  "bank_statement_lines": [
    {"amount": 5000.00, "date": "2026-07-02", "description": "工资入账"}
  ]
}
```

### 3.6 知识库 → 全文索引

OCR 全文直接写入 `attachment.index_content`，利用 Odoo 内置全文检索。

## 4. 模块结构

```
l10n_cn_ocr/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── ocr_engine.py          # faster-paddle 封装
│   ├── pdf_processor.py       # PDF → PNG / OFD → text
│   ├── extract_override.py    # 覆盖 extract.mixin
│   └── knowledge_ocr.py       # 知识库全文索引
├── rules/
│   ├── __init__.py
│   ├── base_rule.py           # 抽象规则引擎基类
│   ├── invoice_rules.py       # 发票规则（YAML + 坐标）
│   ├── expense_rules.py       # 费用规则
│   ├── statement_rules.py     # 对账单规则（表格识别）
│   └── templates/             # YAML 模板
│       ├── default_cn_invoice.yaml
│       └── default_cn_expense.yaml
├── tests/
│   ├── __init__.py
│   ├── samples/               # 测试样本
│   ├── test_invoice_rules.py
│   ├── test_expense_rules.py
│   └── test_statement_rules.py
└── README.md
```

## 5. 关键接口

### OCR 引擎

```python
class OcrEngine:
    """faster-paddle 封装，线程安全"""
    
    def __init__(self, model_size='tiny'):
        # 首次调用自动下载模型（~6MB tiny / ~31MB small）
        self.engine = faster_paddle.OcrEngine(model_size=model_size)
    
    def ocr(self, image: bytes) -> list[dict]:
        """返回按阅读顺序排序的 [{text, confidence, bounds}, ...]"""
    
    @staticmethod
    def full_text(results: list[dict]) -> str:
        """拼接全文用于知识库索引"""
```

### 规则引擎基类

```python
class BaseRuleEngine:
    """规则引擎抽象基类"""
    
    def __init__(self, ocr_results: list[dict]):
        self.lines = ocr_results  # [{text, confidence, bounds}]
    
    def parse(self) -> dict:
        """返回 IAP 兼容 dict"""
        raise NotImplementedError
    
    def _match_keyword(self, keywords: list[str]) -> str | None:
        """关键词右侧取文本"""
    
    def _match_regex(self, pattern: str, text: str) -> str | None:
        """正则提取"""
    
    def _region(self, x_range, y_range) -> list[dict]:
        """按坐标区域过滤文本块"""
```

### 覆盖 extract.mixin

```python
class ExtractMixinOverride(models.AbstractModel):
    _inherit = 'extract.mixin'
    
    def _get_ocr_option_can_extract(self):
        return True  # 始终可用
    
    def _contact_iap_extract(self, pathinfo, params):
        # 本地 pipeline，见 3.2
        ...
    
    def _get_iap_account(self):
        # 返回 dummy，不检查 token
        return self.env['iap.account']
```

## 6. 依赖

| 依赖 | 协议 | 用途 |
|------|------|------|
| `faster-paddle` | MIT | OCR 引擎 |
| `pdf2image` | MIT | PDF → PNG（调系统 pdftoppm） |
| `pyyaml` | MIT | YAML 模板解析 |
| `pillow` | HPND | 已在 Odoo venv |
| 系统: `poppler-utils` | GPL | pdftoppm（子进程调用，合规） |

```bash
apt install poppler-utils
pip install faster-paddle pdf2image pyyaml
```

## 7. 配置

Settings → 一般设置 → 本地 OCR：

- OCR 模型精度: Tiny（默认）/ Small
- PDF 扫描 DPI: 200/300
- 文档类型: 发票 / 费用 / 对账单 / 知识库

## 8. 错误处理

| 场景 | 处理 |
|------|------|
| faster-paddle 未安装 | UserError 提示安装 |
| PDF 加密 | error_password_protected |
| PDF 转换失败 | error_pdf_conversion_to_images |
| OCR 无结果 | 字段留空，不阻塞 |
| 模板未匹配 | 坐标兜底 + 日志警告 |
| 全电发票 OFD | 专用解析器提取 |

## 9. 后续可扩展

- YAML 模板市场（社区贡献各供应商模板）
- LLM 兜底：接入 `apexive/odoo-llm` 或 `ai_fields` 处理边缘案例
- 批量并发优化：`OCR_THREADS` / `REC_POOL` 环境变量
- OCR 结果缓存减少重复识别
- 手写体模型切换（PP-OCRv6 rec 模型支持）

## 10. 参考项目

- [invoice2data](https://github.com/invoice-x/invoice2data) — YAML 模板驱动发票提取
- [apexive/odoo-llm](https://github.com/apexive/odoo-llm) — Odoo LLM 框架，含 OCR Mistral 工具
- [PaulArgoud/account-invoice-digitize-ai](https://github.com/PaulArgoud/account-invoice-digitize-ai) — AI 替代 IAP OCR
- [Odoo PR #234390](https://github.com/odoo/odoo/pull/234390) — attachment_indexation PDF 增强
- [Simplico - 中国发票 OCR](https://simplico.net/2026/05/10/why-odoos-built-in-invoice-ocr-fails-on-tax-documents-and-what-to-do-about-it-zh/) — PaddleOCR + LLM 架构验证
