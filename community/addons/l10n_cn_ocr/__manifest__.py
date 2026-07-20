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
