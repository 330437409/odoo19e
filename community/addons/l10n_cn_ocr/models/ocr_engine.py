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
