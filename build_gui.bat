@echo off
echo ================================
echo MarkItDown GUI パッケージビルド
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
if exist "dist\markitdown-gui.exe" del /q "dist\markitdown-gui.exe"

REM ビルド実行
echo ビルド開始...
pyinstaller markitdown_gui.spec

if errorlevel 1 (
    echo ビルド失敗
    exit /b 1
)

echo.
echo ================================
echo ビルド完了
echo 実行ファイル: dist\markitdown-gui.exe
echo ================================
echo.
echo 使い方:
echo   1. dist\markitdown-gui.exe をダブルクリック
echo   2. GUIから入力ファイル/フォルダを選択
echo   3. 変換開始ボタンをクリック
echo.
echo 注意: 実行ファイルと同じ場所に .env を配置してください
echo.
