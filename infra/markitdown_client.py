import io
from typing import Union
from pathlib import Path
from azure.core.credentials import AzureKeyCredential
from markitdown import MarkItDown

from config.settings import settings


class MarkItDownClient:
    """MarkItDown + Azure Document Intelligence ラッパー"""

    def __init__(self):
        credential = AzureKeyCredential(settings.docintel_key)
        self._md = MarkItDown(
            docintel_endpoint=settings.docintel_endpoint,
            docintel_credential=credential,
            docintel_file_types=settings.docintel_file_types,
            docintel_api_version=settings.docintel_api_version,
        )

    def convert_path(self, path: Union[str, Path]) -> str:
        """ローカルパスのファイルをMarkdown文字列に変換"""
        result = self._md.convert(str(path))
        return result.text_content

    def convert_bytes(self, data: bytes, blob_name: str = None) -> str:
        """バイト列をMarkdown文字列に変換（Blobなど向け）"""
        stream = io.BytesIO(data)
        result = self._md.convert(stream, file_extension=blob_name)
        return result.text_content
