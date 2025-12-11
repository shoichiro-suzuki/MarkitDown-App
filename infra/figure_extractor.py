"""図形切り出しモジュール"""
import logging
from pathlib import Path
from dataclasses import dataclass

import fitz  # PyMuPDF
from PIL import Image

logger = logging.getLogger(__name__)


@dataclass
class ExtractedFigure:
    """切り出された図形情報"""
    figure_id: str
    page_number: int
    image_path: Path
    original_polygon: list


class FigureExtractor:
    """Document Intelligence座標を使って図形を切り出す"""

    def __init__(self, dpi: int = 150):
        """
        Args:
            dpi: PDF→画像変換時の解像度
        """
        self.dpi = dpi

    def extract_figures_from_pdf(
        self,
        pdf_path: Path,
        figures: list,
        pages: list,
        output_dir: Path
    ) -> list[ExtractedFigure]:
        """PDFから図形を切り出して画像保存

        Args:
            pdf_path: 入力PDFパス
            figures: Document Intelligenceのfigures配列
            pages: Document Intelligenceのpages配列
            output_dir: 図形画像の出力ディレクトリ

        Returns:
            切り出した図形情報のリスト
        """
        if not figures:
            logger.info("図形なし")
            return []

        output_dir.mkdir(parents=True, exist_ok=True)
        extracted = []

        doc = fitz.open(pdf_path)

        try:
            for fig_idx, figure in enumerate(figures):
                figure_id = figure.id if hasattr(figure, 'id') and figure.id else f"fig{fig_idx + 1}"
                bounding_regions = figure.bounding_regions if hasattr(figure, 'bounding_regions') else []

                for region in bounding_regions:
                    page_num = region.page_number  # 1-indexed
                    polygon = region.polygon

                    if page_num < 1 or page_num > len(doc):
                        logger.warning(f"無効なページ番号: {page_num}")
                        continue

                    # ページ情報取得
                    page_info = self._get_page_info(pages, page_num)
                    if not page_info:
                        logger.warning(f"ページ情報なし: page {page_num}")
                        continue

                    # ページを画像化
                    page = doc[page_num - 1]
                    mat = fitz.Matrix(self.dpi / 72, self.dpi / 72)
                    pix = page.get_pixmap(matrix=mat)
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

                    # 座標変換してクロップ
                    bbox = self._polygon_to_bbox(
                        polygon,
                        page_info['width'],
                        page_info['height'],
                        page_info['unit'],
                        pix.width,
                        pix.height
                    )

                    if bbox:
                        cropped = img.crop(bbox)
                        output_path = output_dir / f"page{page_num}_{figure_id}.png"
                        cropped.save(output_path, "PNG")
                        logger.info(f"図形保存: {output_path}")

                        extracted.append(ExtractedFigure(
                            figure_id=figure_id,
                            page_number=page_num,
                            image_path=output_path,
                            original_polygon=polygon
                        ))
        finally:
            doc.close()

        return extracted

    def extract_figures_from_image(
        self,
        image_path: Path,
        figures: list,
        pages: list,
        output_dir: Path
    ) -> list[ExtractedFigure]:
        """画像ファイルから図形を切り出し

        Args:
            image_path: 入力画像パス
            figures: Document Intelligenceのfigures配列
            pages: Document Intelligenceのpages配列
            output_dir: 図形画像の出力ディレクトリ
        """
        if not figures:
            logger.info("図形なし")
            return []

        output_dir.mkdir(parents=True, exist_ok=True)
        extracted = []

        img = Image.open(image_path)
        img_width, img_height = img.size

        for fig_idx, figure in enumerate(figures):
            figure_id = figure.id if hasattr(figure, 'id') and figure.id else f"fig{fig_idx + 1}"
            bounding_regions = figure.bounding_regions if hasattr(figure, 'bounding_regions') else []

            for region in bounding_regions:
                page_num = region.page_number
                polygon = region.polygon

                page_info = self._get_page_info(pages, page_num)
                if not page_info:
                    continue

                bbox = self._polygon_to_bbox(
                    polygon,
                    page_info['width'],
                    page_info['height'],
                    page_info['unit'],
                    img_width,
                    img_height
                )

                if bbox:
                    cropped = img.crop(bbox)
                    output_path = output_dir / f"page{page_num}_{figure_id}.png"
                    cropped.save(output_path, "PNG")
                    logger.info(f"図形保存: {output_path}")

                    extracted.append(ExtractedFigure(
                        figure_id=figure_id,
                        page_number=page_num,
                        image_path=output_path,
                        original_polygon=polygon
                    ))

        return extracted

    def _get_page_info(self, pages: list, page_number: int) -> dict | None:
        """ページ情報を取得"""
        for page in pages:
            if page.page_number == page_number:
                return {
                    'width': page.width,
                    'height': page.height,
                    'unit': page.unit if hasattr(page, 'unit') else 'inch'
                }
        return None

    def _polygon_to_bbox(
        self,
        polygon: list,
        page_width: float,
        page_height: float,
        unit: str,
        image_width: int,
        image_height: int
    ) -> tuple | None:
        """polygon座標をピクセルbboxに変換

        Args:
            polygon: [x1,y1, x2,y2, x3,y3, x4,y4] 形式の座標リスト
            page_width: ページ幅（unitで指定された単位）
            page_height: ページ高さ
            unit: 単位（inch/pixel）
            image_width: 出力画像幅（ピクセル）
            image_height: 出力画像高さ（ピクセル）

        Returns:
            (left, top, right, bottom) のタプル、または無効な場合None
        """
        if not polygon or len(polygon) < 8:
            return None

        # polygon = [x1,y1, x2,y2, x3,y3, x4,y4]
        xs = [polygon[i] for i in range(0, len(polygon), 2)]
        ys = [polygon[i] for i in range(1, len(polygon), 2)]

        # スケール計算
        scale_x = image_width / page_width
        scale_y = image_height / page_height

        # バウンディングボックス計算
        left = int(min(xs) * scale_x)
        top = int(min(ys) * scale_y)
        right = int(max(xs) * scale_x)
        bottom = int(max(ys) * scale_y)

        # マージン追加（境界ぎりぎりだと見切れる場合があるため）
        margin = 2
        left = max(0, left - margin)
        top = max(0, top - margin)
        right = min(image_width, right + margin)
        bottom = min(image_height, bottom + margin)

        # 有効性チェック
        if right <= left or bottom <= top:
            return None

        return (left, top, right, bottom)
