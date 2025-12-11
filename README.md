# MarkItDown 変換ツール

MarkItDown + Azure Document Intelligence を使ったドキュメント→Markdown変換ツール

## 機能

- **ローカルファイル変換**: PDF/Office文書をMarkdownに変換
- **Azure Document Intelligence連携**: スキャンPDF・画像のOCR対応
- **フォルダ一括変換**: 対象拡張子を指定して一括処理

## セットアップ

### 1. 仮想環境作成

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Mac/Linux
```

### 2. 依存関係インストール

```bash
pip install -r requirements.txt
```

### 3. 環境変数設定

`.env.example` をコピーして `.env` を作成し、必要な値を設定:

```bash
cp .env.example .env
```

`.env` の編集:
```
DOCINTEL_ENDPOINT=https://your-resource.cognitiveservices.azure.com/
DOCINTEL_KEY=your-key
```

## 使い方

### 単一ファイル変換

```bash
python app.py local file <input-file> --output <output-file>
```

例:
```bash
python app.py local file ./docs/sample.pdf --output ./output/sample.md
```

### フォルダ一括変換

```bash
python app.py local folder --input <input-dir> --output <output-dir> --ext <extensions>
```

例:
```bash
python app.py local folder --input ./docs --output ./docs_md --ext .pdf --ext .docx
```

デフォルト設定で実行:
```bash
python app.py local folder
```

## プロジェクト構成

```
.
├── app.py                    # エントリーポイント
├── config/
│   └── settings.py           # 設定管理
├── core/
│   ├── models.py             # データモデル
│   └── converter_service.py  # 変換ユースケース
├── infra/
│   ├── markitdown_client.py  # MarkItDownラッパー
│   └── local_fs_repo.py      # ファイルシステム操作
└── ui/
    └── cli.py                # CLIコマンド
```

## 対応ファイル形式

- PDF
- Word (.docx)
- PowerPoint (.pptx)
- Excel (.xlsx)
- 画像 (.png, .jpg, .jpeg, .tif, .tiff)

## パッケージ化（配布用実行ファイル作成）

```bash
# Windows
build.bat

# Mac/Linux
chmod +x build.sh
./build.sh
```

実行ファイルは `dist/markitdown.exe` に生成されます。

詳細は [docs/build_guide.md](docs/build_guide.md) を参照。

## ドキュメント

- [CLAUDE.md](CLAUDE.md): Claude操作ルール
- [docs/DOCUMENT_MANAGEMENT.md](docs/DOCUMENT_MANAGEMENT.md): ドキュメント管理ガイド
- [docs/TODOS.md](docs/TODOS.md): 実装タスク一覧
- [docs/app_plan.md](docs/app_plan.md): アプリケーション設計
- [docs/build_guide.md](docs/build_guide.md): ビルドガイド
