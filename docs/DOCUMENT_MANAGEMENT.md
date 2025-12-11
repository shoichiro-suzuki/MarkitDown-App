# ドキュメント管理ガイド

## 目的
- docs配下に仕様・設計・運用メモを集約し、コード変更と同期
- 作業前後に最低限の前提と差分を記録

## 配置と命名
- `docs/<topic>.md`: 機能単位で作成
- `CLAUDE.md`: Claude操作ルール・制約
- 補助資料はdocs/に配置し、関連ファイルへのパスを記載

## 現在のドキュメント一覧
- [CLAUDE.md](../CLAUDE.md): Claude操作ルール（言語設定・ドキュメント簡潔性・依存管理・既存モジュール優先）
- [app_plan.md](app_plan.md): アプリケーション全体設計（3層アーキテクチャ・モジュール構成）
- [markitdown_app_plan.md](markitdown_app_plan.md): MarkItDownアプリケーション詳細計画
- [document_intelligence_integration_plan.md](document_intelligence_integration_plan.md): Document Intelligence統合計画

## 運用フロー
- **作業前**: 関連メモ確認。無ければdocs/<topic>.mdを作成し背景・スコープ・前提を箇条書き
- **作業後**: 変更した仕様・入出力・依存・環境変数・手順・既知課題を追記
- **新規ファイル**: 目的と参照先を明記

## 記述基準
- 箇条書き・短文で要点のみ（CLAUDE.mdの簡潔性ルール適用）
- パスとコマンドは実行可能な形で記載、機密値は伏せ字
- 冗長な説明・おせっかいな補足を排除

## 参照・更新マトリクス

| 作業内容 | 参照すべき | 更新すべき |
|---------|----------|----------|
| 全体設計変更 | app_plan.md | app_plan.md |
| MarkItDown統合 | markitdown_app_plan.md | markitdown_app_plan.md |
| DocInt統合 | document_intelligence_integration_plan.md | document_intelligence_integration_plan.md |
| Claude運用ルール変更 | CLAUDE.md | CLAUDE.md |
| 新規機能追加 | app_plan.md | 該当topic.md（新規作成） |
