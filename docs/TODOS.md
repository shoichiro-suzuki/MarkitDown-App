# 実装タスク一覧

## ステータス凡例
- ✅ 完了
- 🔄 進行中
- ⏸️ 保留
- ❌ 未着手

---

## フェーズ1: 基盤構築

### 1.1 環境・設定
- [✅] Python 3.10以上の仮想環境（`.venv`）
- [✅] 依存ライブラリインストール（`requirements.txt`）
- [❌] 環境変数管理（`.env`）
- [❌] 設定モジュール実装（`config/settings.py`）

### 1.2 コア変換エンジン
- [❌] MarkItDown + DocIntelラッパー実装（`infra/markitdown_client.py`）
  - MarkItDownクライアント初期化
  - Document Intelligence連携設定
  - 対象拡張子制御（`.pdf`, `.tif`, `.png`, `.jpg`, `.jpeg`等）
  - API version指定（`2024-11-30`）

### 1.3 データモデル
- [❌] 変換結果モデル（`core/models.py`）
  - ConversionResult: source, dest, success, error

---

## フェーズ2: 用途1（ローカル変換）

### 2.1 ローカルFS操作
- [❌] ローカルファイルリポジトリ（`infra/local_fs_repo.py`）
  - ファイル列挙（拡張子フィルタ）
  - Markdown出力パス生成

### 2.2 ローカル変換サービス
- [❌] ローカル変換ユースケース（`core/converter_service.py`）
  - 単一ファイル変換
  - フォルダ一括変換
  - 既存`.md`スキップ
  - エラーハンドリング

### 2.3 CLI（ローカル用）
- [❌] CLIコマンド実装（`ui/cli.py`）
  - `local file <path>`: 単一ファイル変換
  - `local folder --input <dir> --output <dir> --ext <exts>`: フォルダ一括変換
  - 進捗表示・結果サマリ

---

## フェーズ3: 用途2（Blob変換）

### 3.1 Blob操作
- [❌] Blobリポジトリ（`infra/blob_repo.py`）
  - Blob列挙（拡張子フィルタ）
  - Blobダウンロード（バイトストリーム）
  - Blobアップロード
  - 存在チェック

### 3.2 Blob変換サービス
- [❌] Blob変換ユースケース（`core/converter_service.py`）
  - コンテナ内Blob一括変換
  - ストリーム経由変換（`io.BytesIO`）
  - 既存`.md` Blobスキップ
  - エラーハンドリング

### 3.3 CLI（Blob用）
- [❌] CLIコマンド追加（`ui/cli.py`）
  - `blob sync --src-container <name> --dst-container <name> --ext <exts>`: コンテナ同期
  - 進捗表示・結果サマリ

---

## フェーズ4: 運用・品質

### 4.1 ログ・監視
- [❌] ロギング設定（`infra/logging_config.py`）
  - 構造化ログ
  - ファイル・コンソール出力
  - レベル設定

### 4.2 エラーハンドリング
- [❌] リトライ機構
- [❌] タイムアウト設定
- [❌] 失敗ファイル再実行サポート

### 4.3 テスト
- [❌] 単体テスト
  - MarkItDownクライアント
  - ローカルFS/Blobリポジトリ
  - 変換サービス
- [❌] 結合テスト
  - ローカル変換E2E
  - Blob変換E2E

---

## フェーズ5: 拡張・最適化

### 5.1 性能改善
- [⏸️] 並列処理（`concurrent.futures`）
- [⏸️] ストリーミング対応（大容量ファイル）

### 5.2 配布
- [⏸️] PyInstaller設定
- [⏸️] 実行ファイル生成・配布

### 5.3 将来構想
- [⏸️] Azure Functions移植
- [⏸️] Blob Trigger対応
- [⏸️] GUI実装（`ui/gui.py`）

---

## 補足：実装順序

1. **最小動作確認**: 1.1 → 1.2 → 2.1 → 2.2（単一ファイル）
2. **ローカル完成**: 2.3（CLI） → 4.1（ログ）
3. **Blob対応**: 3.1 → 3.2 → 3.3
4. **品質向上**: 4.2 → 4.3
5. **拡張**: 5.x（必要に応じて）
