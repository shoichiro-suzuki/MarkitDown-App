import io
import logging
from typing import Union
from pathlib import Path
from azure.core.credentials import AzureKeyCredential
from markitdown import MarkItDown

from config.settings import settings
from infra.custom_docintel_converter import CustomDocIntelConverter

logger = logging.getLogger(__name__)


class MarkItDownClient:
    """MarkItDown + Azure Document Intelligence ラッパー"""

    def __init__(self, use_docintel: bool = None):
        """
        Args:
            use_docintel: OCR使用フラグ。Noneの場合は設定ファイルの値を使用
        """
        if use_docintel is None:
            use_docintel = settings.docintel_enabled

        self.use_docintel = use_docintel
        self.docintel_configured = False
        self.custom_converter = None

        if use_docintel and settings.docintel_endpoint and settings.docintel_key:
            # カスタムDocument Intelligenceコンバータを使用（MarkItDownのバグ回避）
            self.custom_converter = CustomDocIntelConverter(
                settings.docintel_endpoint,
                settings.docintel_key
            )
            # MarkItDownは標準モードで初期化（フォールバック用）
            self._md = MarkItDown()
            self.docintel_configured = True
            logger.info(f"Document Intelligence有効（カスタムコンバータ使用） - 対象拡張子: {settings.docintel_file_types}")
        else:
            # OCR無効化: MarkItDown標準変換のみ
            self._md = MarkItDown()
            logger.info("Document Intelligence無効 - MarkItDown標準変換のみ使用")

    def convert_path(self, path: Union[str, Path]) -> str:
        """ローカルパスのファイルをMarkdown文字列に変換"""
        path_obj = Path(path)
        ext = path_obj.suffix.lower()

        # DocInt対象拡張子かチェック
        will_use_docintel = (
            self.docintel_configured and
            ext in settings.docintel_file_types
        )

        if will_use_docintel:
            logger.info(f"[{path_obj.name}] Document Intelligence使用予定（カスタムコンバータ）")
        else:
            logger.info(f"[{path_obj.name}] MarkItDown標準変換使用")

        try:
            # カスタムコンバータを優先使用
            if will_use_docintel and self.custom_converter:
                markdown_text = self.custom_converter.convert_file(path_obj)
                text_len = len(markdown_text)
                logger.info(f"[{path_obj.name}] Document Intelligence変換完了 - {text_len}文字")
                return markdown_text
            else:
                # 標準MarkItDown変換
                result = self._md.convert(str(path))
                text_len = len(result.text_content)
                logger.info(f"[{path_obj.name}] MarkItDown標準変換完了 - {text_len}文字")
                return result.text_content

        except Exception as e:
            logger.error(f"[{path_obj.name}] 変換失敗: {e}")
            raise

    def convert_bytes(self, data: bytes, blob_name: str = None) -> str:
        """バイト列をMarkdown文字列に変換（Blobなど向け）"""
        # 拡張子判定
        will_use_docintel = False
        if blob_name:
            ext = Path(blob_name).suffix.lower()
            will_use_docintel = (
                self.docintel_configured and
                ext in settings.docintel_file_types
            )

        try:
            # カスタムコンバータを優先使用
            if will_use_docintel and self.custom_converter:
                markdown_text = self.custom_converter.convert_bytes(data)
                text_len = len(markdown_text)
                logger.info(f"[{blob_name}] Document Intelligence変換完了 - {text_len}文字")
                return markdown_text
            else:
                # 標準MarkItDown変換
                stream = io.BytesIO(data)
                result = self._md.convert(stream, file_extension=blob_name)
                text_len = len(result.text_content)
                logger.info(f"[{blob_name}] MarkItDown標準変換完了 - {text_len}文字")
                return result.text_content

        except Exception as e:
            logger.error(f"[{blob_name}] 変換失敗: {e}")
            raise
