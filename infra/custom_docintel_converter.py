"""カスタムDocument Intelligenceコンバータ（MarkItDownのバグ回避版）"""
import io
from typing import BinaryIO, Any
from pathlib import Path

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential


class CustomDocIntelConverter:
    """Document Intelligence直接呼び出しコンバータ（別プロジェクトの動作確認済み方式）"""

    def __init__(self, endpoint: str, key: str):
        self.client = DocumentIntelligenceClient(
            endpoint,
            AzureKeyCredential(key)
        )

    def convert_file(self, file_path: Path) -> str:
        """ファイルパスからMarkdownに変換"""
        with open(file_path, "rb") as f:
            return self._convert_stream(f)

    def convert_bytes(self, data: bytes) -> str:
        """バイト列からMarkdownに変換"""
        stream = io.BytesIO(data)
        return self._convert_stream(stream)

    def _convert_stream(self, stream: BinaryIO) -> str:
        """ストリームからMarkdownに変換（内部メソッド）"""
        poller = self.client.begin_analyze_document(
            "prebuilt-layout",
            body=stream,
            output_content_format="markdown",
        )
        result = poller.result()
        return result.content
