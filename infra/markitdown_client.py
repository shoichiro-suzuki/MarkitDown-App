import io
import logging
import re
from typing import Union
from pathlib import Path
from azure.core.credentials import AzureKeyCredential
from markitdown import MarkItDown

from config.settings import settings
from infra.custom_docintel_converter import CustomDocIntelConverter, DocIntelResult
from infra.figure_extractor import FigureExtractor, ExtractedFigure

logger = logging.getLogger(__name__)


class MarkItDownClient:
    """MarkItDown + Azure Document Intelligence ラッパー"""

    def __init__(self, use_docintel: bool = None, extract_figures: bool = False):
        """
        Args:
            use_docintel: OCR使用フラグ。Noneの場合は設定ファイルの値を使用
            extract_figures: 図形抽出フラグ
        """
        if use_docintel is None:
            use_docintel = settings.docintel_enabled

        self.use_docintel = use_docintel
        self.extract_figures = extract_figures
        self.docintel_configured = False
        self.custom_converter = None
        self.figure_extractor = FigureExtractor() if extract_figures else None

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

    def convert_path(self, path: Union[str, Path], figures_output_dir: Path = None) -> str:
        """ローカルパスのファイルをMarkdown文字列に変換

        Args:
            path: 入力ファイルパス
            figures_output_dir: 図形出力ディレクトリ（extract_figures=True時に必要）

        Returns:
            Markdown文字列
        """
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
                # 図形抽出モードかどうかで分岐
                should_extract = self.extract_figures and figures_output_dir is not None

                result = self.custom_converter.convert_file(path_obj, extract_figures=should_extract)

                if should_extract and isinstance(result, DocIntelResult):
                    markdown_text = result.content
                    extracted_figures = self._extract_and_embed_figures(
                        path_obj, result, figures_output_dir
                    )
                    if extracted_figures:
                        markdown_text = self._embed_figure_references(
                            markdown_text, extracted_figures, figures_output_dir
                        )
                    text_len = len(markdown_text)
                    logger.info(f"[{path_obj.name}] Document Intelligence変換完了（図形{len(extracted_figures)}件）- {text_len}文字")
                    return markdown_text
                else:
                    markdown_text = result if isinstance(result, str) else result.content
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

    def _extract_and_embed_figures(
        self,
        source_path: Path,
        doc_result: DocIntelResult,
        output_dir: Path
    ) -> list[ExtractedFigure]:
        """図形を抽出"""
        if not self.figure_extractor or not doc_result.figures:
            return []

        ext = source_path.suffix.lower()

        if ext == '.pdf':
            return self.figure_extractor.extract_figures_from_pdf(
                source_path, doc_result.figures, doc_result.pages, output_dir
            )
        elif ext in {'.png', '.jpg', '.jpeg', '.tif', '.tiff'}:
            return self.figure_extractor.extract_figures_from_image(
                source_path, doc_result.figures, doc_result.pages, output_dir
            )
        else:
            logger.warning(f"図形抽出未対応の形式: {ext}")
            return []

    def _embed_figure_references(
        self,
        markdown_text: str,
        figures: list[ExtractedFigure],
        figures_dir: Path
    ) -> str:
        """Markdown内に図形参照を埋め込む

        Document Intelligenceが生成する<figure>タグを画像参照に置換
        """
        # <figure>タグがある場合は置換、なければ末尾に追加
        figure_pattern = re.compile(r'<figure>.*?</figure>', re.DOTALL)
        figure_matches = list(figure_pattern.finditer(markdown_text))

        if figure_matches and len(figure_matches) >= len(figures):
            # <figure>タグを画像参照に置換（逆順で処理して位置ずれを防ぐ）
            result = markdown_text
            # figuresとfigure_matchesをペアにして逆順で処理
            pairs = list(zip(figures, figure_matches[:len(figures)]))
            for figure, match in reversed(pairs):
                rel_path = figure.image_path.name
                img_ref = f"![Figure {figure.figure_id}](./{figures_dir.name}/{rel_path})"
                result = result[:match.start()] + img_ref + result[match.end():]
            return result
        else:
            # <figure>タグがない場合は末尾に図形セクションを追加
            figure_section = "\n\n## Figures\n\n"
            for figure in figures:
                rel_path = figure.image_path.name
                figure_section += f"![Figure {figure.figure_id}](./{figures_dir.name}/{rel_path})\n\n"
            return markdown_text + figure_section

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
