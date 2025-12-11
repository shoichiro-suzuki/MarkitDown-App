# ビルドガイド

## PyInstallerでのパッケージ化手順

### 前提条件

- Python 3.10以上
- 仮想環境（`.venv`）作成済み
- 依存ライブラリインストール済み

### ビルド実行

#### Windows

```bash
build.bat
```

#### Mac/Linux

```bash
chmod +x build.sh
./build.sh
```

### 手動ビルド

```bash
# 仮想環境有効化
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Mac/Linux

# PyInstallerインストール
pip install pyinstaller

# ビルド実行
pyinstaller markitdown.spec
```

### 生成物

- **実行ファイル**: `dist/markitdown.exe` (Windows) / `dist/markitdown` (Mac/Linux)
- 単一ファイル形式（依存関係すべて含む）

### 配布

`dist/markitdown.exe` を配布先にコピーして実行

### 環境変数設定

実行ファイルと同じディレクトリに `.env` を配置:

```
DOCINTEL_ENDPOINT=https://your-resource.cognitiveservices.azure.com/
DOCINTEL_KEY=your-key
```

### 使用例

```bash
# 単一ファイル変換
dist\markitdown.exe local file sample.pdf --output sample.md

# フォルダ一括変換
dist\markitdown.exe local folder --input ./docs --output ./docs_md
```

## トラブルシューティング

### ビルドエラー

- `.venv` が存在しない → `python -m venv .venv` で作成
- PyInstallerがない → `pip install pyinstaller`

### 実行時エラー

- 環境変数未設定 → `.env` ファイルを作成
- Document Intelligence接続失敗 → エンドポイント・キーを確認
