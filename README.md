# MarkItDown 変換ツール

MarkItDown + Azure Document Intelligence を使ったドキュメント→Markdown変換ツール

## 機能

- **ローカルファイル変換**: PDF/Office文書をMarkdownに変換
- **Azure Document Intelligence連携**: スキャンPDF・画像のOCR対応
  - GUI/CLIでOCR有効/無効を切り替え可能
  - テキスト埋め込みPDFは標準変換、スキャン画像はOCR処理
- **図形抽出・埋め込み**: Document Intelligenceの座標情報を使って図形を画像として切り出し、Markdownに埋め込み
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

### GUI版（推奨）

```bash
python app_gui.py
```

GUIから以下の操作が可能:
- 単一ファイル/フォルダ一括変換の選択
- ファイルブラウザで入力・出力パス指定
- 対象拡張子の選択
- 変換進捗・ログのリアルタイム表示

### CLI版

#### 単一ファイル変換

```bash
python app.py local file <input-file> --output <output-file>
```

例:
```bash
python app.py local file ./docs/sample.pdf --output ./output/sample.md
```

図形抽出を有効にする場合:
```bash
python app.py local file ./docs/sample.pdf --extract-figures
```

#### フォルダ一括変換

```bash
python app.py local folder --input <input-dir> --output <output-dir> --ext <extensions>
```

例:
```bash
python app.py local folder --input ./docs --output ./docs_md --ext .pdf --ext .docx
```

図形抽出を有効にする場合:
```bash
python app.py local folder --input ./docs --output ./docs_md --extract-figures
```

デフォルト設定で実行:
```bash
python app.py local folder
```

## プロジェクト構成

```
.
├── app.py                    # CLIエントリーポイント
├── app_gui.py                # GUIエントリーポイント
├── config/
│   └── settings.py           # 設定管理
├── core/
│   ├── models.py             # データモデル
│   └── converter_service.py  # 変換ユースケース
├── infra/
│   ├── markitdown_client.py  # MarkItDownラッパー
│   ├── custom_docintel_converter.py  # Document Intelligence直接呼び出し
│   ├── figure_extractor.py   # 図形切り出しモジュール
│   └── local_fs_repo.py      # ファイルシステム操作
└── ui/
    ├── cli.py                # CLIコマンド
    └── gui.py                # GUIアプリケーション
```

## 対応ファイル形式

- PDF
- Word (.docx)
- PowerPoint (.pptx)
- Excel (.xlsx)
- 画像 (.png, .jpg, .jpeg, .tif, .tiff)

## パッケージ化（配布用実行ファイル作成）

### CLI版のみビルド

```bash
.\build.bat
```

### GUI版のみビルド

```bash
.\build_gui.bat
```

### 両方ビルド

```bash
.\build_all.bat
```

### 生成物

- **CLI版**: `dist\markitdown.exe` - コマンドライン実行
- **GUI版**: `dist\markitdown-gui.exe` - GUIアプリケーション（ダブルクリック起動）

詳細は [docs/build_guide.md](docs/build_guide.md) を参照。

## ドキュメント

- [CLAUDE.md](CLAUDE.md): Claude操作ルール
- [docs/DOCUMENT_MANAGEMENT.md](docs/DOCUMENT_MANAGEMENT.md): ドキュメント管理ガイド
- [docs/TODOS.md](docs/TODOS.md): 実装タスク一覧
- [docs/app_plan.md](docs/app_plan.md): アプリケーション設計
- [docs/build_guide.md](docs/build_guide.md): ビルドガイド
