"""カスタムDocument Intelligenceコンバータ（MarkItDownのバグ回避版）"""
import io
from typing import BinaryIO, NamedTuple
from pathlib import Path
from dataclasses import dataclass

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeResult
from azure.core.credentials import AzureKeyCredential


@dataclass
class DocIntelResult:
    """Document Intelligence解析結果"""
    content: str  # Markdownテキスト
    figures: list  # 図形情報リスト
    pages: list  # ページ情報リスト
    raw_result: AnalyzeResult  # 生の解析結果


class CustomDocIntelConverter:
    """Document Intelligence直接呼び出しコンバータ（別プロジェクトの動作確認済み方式）"""

    def __init__(self, endpoint: str, key: str):
        self.client = DocumentIntelligenceClient(
            endpoint,
            AzureKeyCredential(key)
        )

    def convert_file(self, file_path: Path, extract_figures: bool = False) -> str | DocIntelResult:
        """ファイルパスからMarkdownに変換

        Args:
            file_path: 入力ファイルパス
            extract_figures: Trueの場合、図形情報含むDocIntelResultを返す
        """
        with open(file_path, "rb") as f:
            return self._convert_stream(f, extract_figures)

    def convert_bytes(self, data: bytes, extract_figures: bool = False) -> str | DocIntelResult:
        """バイト列からMarkdownに変換"""
        stream = io.BytesIO(data)
        return self._convert_stream(stream, extract_figures)

    def _convert_stream(self, stream: BinaryIO, extract_figures: bool = False) -> str | DocIntelResult:
        """ストリームからMarkdownに変換（内部メソッド）"""
        poller = self.client.begin_analyze_document(
            "prebuilt-layout",
            body=stream,
            output_content_format="markdown",
        )
        result = poller.result()

        if extract_figures:
            return DocIntelResult(
                content=result.content,
                figures=result.figures if result.figures else [],
                pages=result.pages if result.pages else [],
                raw_result=result
            )
        return result.content
