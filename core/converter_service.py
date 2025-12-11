from pathlib import Path
from typing import Iterable, Set
import logging

from infra.markitdown_client import MarkItDownClient
from infra.local_fs_repo import LocalFSRepository
from core.models import ConversionResult

logger = logging.getLogger(__name__)


class LocalConversionService:
    """ローカルファイル変換サービス"""

    def __init__(self, input_root: str, output_root: str = None, use_ocr: bool = None):
        """
        Args:
            input_root: 入力ルートディレクトリ
            output_root: 出力ルートディレクトリ
            use_ocr: OCR使用フラグ。Noneの場合は設定ファイルの値を使用
        """
        self.repo = LocalFSRepository(input_root)
        self.output_root = Path(output_root) if output_root else None
        self.md_client = MarkItDownClient(use_docintel=use_ocr)

    def convert_file(self, src_path: Path) -> ConversionResult:
        """単一ファイル変換"""
        try:
            markdown = self.md_client.convert_path(src_path)
            dst = self.repo.get_output_path(src_path, self.output_root)
            dst.write_text(markdown, encoding="utf-8")
            return ConversionResult(str(src_path), str(dst), True)
        except Exception as e:
            logger.error(f"変換失敗: {src_path} - {e}")
            return ConversionResult(str(src_path), "", False, error=str(e))

    def convert_folder(self, target_exts: Set[str]) -> Iterable[ConversionResult]:
        """フォルダ一括変換"""
        for src in self.repo.iter_target_files(target_exts):
            dst = self.repo.get_output_path(src, self.output_root)
            if dst.exists():
                logger.info(f"スキップ（既存）: {dst}")
                yield ConversionResult(str(src), str(dst), True, error="already exists")
                continue

            logger.info(f"変換中: {src} -> {dst}")
            yield self.convert_file(src)
