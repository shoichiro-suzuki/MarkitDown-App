#!/bin/bash
set -e

echo "================================"
echo "MarkItDown パッケージビルド"
echo "================================"

# 仮想環境チェック
if [ ! -f ".venv/bin/activate" ]; then
    echo "エラー: 仮想環境が見つかりません"
    echo "python -m venv .venv を実行してください"
    exit 1
fi

# 仮想環境有効化
source .venv/bin/activate

# PyInstallerインストール確認
if ! pip show pyinstaller > /dev/null 2>&1; then
    echo "PyInstallerをインストール中..."
    pip install pyinstaller==6.11.1
fi

# 既存ビルド削除
rm -rf build dist

# ビルド実行
echo "ビルド開始..."
pyinstaller markitdown.spec

echo ""
echo "================================"
echo "ビルド完了"
echo "実行ファイル: dist/markitdown"
echo "================================"
echo ""
echo "使い方:"
echo "  ./dist/markitdown local file sample.pdf"
echo "  ./dist/markitdown local folder --input ./docs --output ./docs_md"
echo ""
