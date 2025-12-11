@echo off
echo ================================
echo MarkItDown パッケージビルド
echo ================================

REM 仮想環境チェック
if not exist ".venv\Scripts\activate.bat" (
    echo エラー: 仮想環境が見つかりません
    echo python -m venv .venv を実行してください
    exit /b 1
)

REM 仮想環境有効化
call .venv\Scripts\activate.bat

REM PyInstallerインストール確認
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo PyInstallerをインストール中...
    pip install pyinstaller==6.11.1
)

REM 既存ビルド削除
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist

REM ビルド実行
echo ビルド開始...
pyinstaller markitdown.spec

if errorlevel 1 (
    echo ビルド失敗
    exit /b 1
)

echo.
echo ================================
echo ビルド完了
echo 実行ファイル: dist\markitdown.exe
echo ================================
echo.
echo 使い方:
echo   dist\markitdown.exe local file sample.pdf
echo   dist\markitdown.exe local folder --input ./docs --output ./docs_md
echo.
