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
