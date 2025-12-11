@echo off
echo ================================
echo MarkItDown 全パッケージビルド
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
    pip install pyinstaller
)

REM 既存ビルド削除
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist

echo.
echo [1/2] CLI版ビルド開始...
pyinstaller markitdown.spec

if errorlevel 1 (
    echo CLI版ビルド失敗
    exit /b 1
)

echo.
echo [2/2] GUI版ビルド開始...
pyinstaller markitdown_gui.spec

if errorlevel 1 (
    echo GUI版ビルド失敗
    exit /b 1
)

echo.
echo ================================
echo 全ビルド完了
echo ================================
echo CLI版: dist\markitdown.exe
echo GUI版: dist\markitdown-gui.exe
echo ================================
echo.
