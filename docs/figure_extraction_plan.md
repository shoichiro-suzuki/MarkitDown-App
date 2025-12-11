# 図形抽出・埋め込み機能 実装計画書

## 背景・課題

- Document IntelligenceでMarkdown変換すると図形データが消失
- Document Intelligence APIレスポンスには`figures`配列に座標情報あり

## 解決アプローチ

Document Intelligence の `figures.boundingRegions.polygon` を使い、元ドキュメントから図形領域を画像として切り出し、Markdownに埋め込む

## データ構造（figures）

```json
{
  "figures": [
    {
      "id": "2.1",
      "boundingRegions": [
        {
          "pageNumber": 2,
          "polygon": [x1, y1, x2, y2, x3, y3, x4, y4]
        }
      ],
      "spans": [{"offset": 639, "length": 289}],
      "elements": ["/paragraphs/23"]
    }
  ]
}
```

- `polygon`: 左上→右上→右下→左下の8座標（4頂点）
- `unit`: ページの単位（inch/pixel）
- `pages.width/height`: ページサイズ

## 実装ステップ

### Phase 1: Document Intelligence生データ取得

**対象**: `infra/custom_docintel_converter.py`

1. `result.content`（Markdown）に加え、`result.figures`と`result.pages`を返却
2. `AnalyzeResult`オブジェクト全体を保持する構造に変更

```python
def _convert_stream(self, stream: BinaryIO) -> AnalyzeResult:
    poller = self.client.begin_analyze_document(...)
    return poller.result()  # content + figures + pages
```

### Phase 2: 図形切り出しモジュール

**新規**: `infra/figure_extractor.py`

1. PDFからページ画像化: `pdf2image`または`PyMuPDF(fitz)`
2. 座標変換: inch→pixel（DPI考慮）
3. 領域切り出し: `Pillow`で矩形クロップ
4. 保存: PNG形式で出力ディレクトリに保存

```python
class FigureExtractor:
    def extract_figures(
        self,
        source_path: Path,
        figures: list,
        pages: list,
        output_dir: Path
    ) -> list[Path]:
        """図形を切り出して画像ファイルとして保存"""
```

### Phase 3: Markdown埋め込み

**対象**: `infra/markitdown_client.py`

1. Document Intelligence結果から図形座標取得
2. 図形切り出し実行
3. Markdownテキスト内の図形プレースホルダを画像参照に置換

```markdown
<!-- 変換前 -->
<figure>...</figure>

<!-- 変換後 -->
![Figure 1](./figures/page2_fig1.png)
```

### Phase 4: 変換サービス統合

**対象**: `core/converter_service.py`

1. 出力ディレクトリ構成: `output/doc_name/` + `output/doc_name/figures/`
2. 変換フロー統合

## ファイル形式別対応

| 形式 | ページ画像化方法 | 必要ライブラリ |
|------|------------------|----------------|
| PDF | pdf2image / PyMuPDF | `pdf2image` or `PyMuPDF` |
| TIFF/画像 | Pillow直接読込 | `Pillow` |
| DOCX/PPTX | 内部画像抽出（ZIP展開） | `python-docx`/`python-pptx` |

## 座標変換ロジック

```python
def polygon_to_bbox(polygon: list, page_width: float, page_height: float,
                    image_width: int, image_height: int) -> tuple:
    """polygon座標をピクセル座標に変換"""
    # polygon = [x1,y1, x2,y2, x3,y3, x4,y4]
    xs = polygon[0::2]
    ys = polygon[1::2]

    # 単位変換（inch → pixel）
    scale_x = image_width / page_width
    scale_y = image_height / page_height

    left = min(xs) * scale_x
    top = min(ys) * scale_y
    right = max(xs) * scale_x
    bottom = max(ys) * scale_y

    return (int(left), int(top), int(right), int(bottom))
```

## 追加依存関係

```txt
# requirements.txt に追加
PyMuPDF>=1.24.0    # PDF操作・ページ画像化
Pillow>=10.0.0     # 画像切り出し
```

## 出力ディレクトリ構成

```
output/
├── document1.md
├── document1_figures/
│   ├── page1_fig1.png
│   └── page2_fig1.png
├── document2.md
└── document2_figures/
    └── page1_fig1.png
```

## リスク・考慮事項

1. **座標精度**: polygonが斜めの場合、矩形クロップでは余白が入る可能性
2. **Office文書**: DOCX/PPTXは埋め込み画像を直接抽出する方式がより確実
3. **パフォーマンス**: PDF→画像変換は重い処理、大量ファイルでは並列化検討
4. **相対パス**: Markdown内の画像参照パスは出力先に応じて調整必要

## 実装優先順位

1. **MVP（PDF対応）**: PDF→図形切り出し→Markdown埋め込み
2. **画像形式対応**: TIFF/PNG/JPG
3. **Office文書対応**: DOCX/PPTX内画像抽出
4. **GUI統合**: 進捗表示、出力プレビュー
