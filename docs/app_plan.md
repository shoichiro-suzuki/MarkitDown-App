ざっくり言うと、
**「変換エンジン（MarkItDown＋DocInt）をコアライブラリ化 → CLI / GUI から同じコアを叩く」**
という形にしておくと、あとから拡張しやすいです。

ここでは、

* 最低限：**CLIで動くローカルアプリ**
* 将来：**簡単なGUIや常駐バッチも載せられる**

ことを前提に設計してみます。

---

## 1. 前提条件・要件の整理

### 機能要件

1. ローカルファイル → Markdown（DocInt付き）

   * 単一ファイル
   * フォルダ一括（拡張子フィルタ付き）

2. Azure Blob 上のファイル → Markdown → Azure Blob へ保存

   * src/dstコンテナ指定
   * 既存 `.md` のスキップ
   * 対象拡張子フィルタ（PDF/画像/Office）

3. 設定

   * Azure Document Intelligence の endpoint, key
   * Azure Storage の connection string
   * デフォルトの対象拡張子
   * 出力先フォルダ／コンテナ

4. ログ・エラーハンドリング

   * どのファイルが成功／失敗したか分かる
   * 失敗理由をログに残す（OCR失敗・DocInt側エラーなど）

### 非機能要件（現実的に気にすべき）

* ローカル実行（ネット接続はDocInt／Blobに必要な分だけ）
* Windows でも動く（前提にしておいた方が無難）
* 将来的に「社内サーバやAzure Functionsに移植しやすい構造」

→ 結論として、**Python製の「コアライブラリ＋CLI」という構造**が一番現実的。

---

## 2. 全体アーキテクチャ

### 3層に分けるとスッキリ

1. **UI層（Interface）**

   * CLI（`python app.py local ...`, `python app.py blob ...`）
   * 将来のWeb GUI / デスクトップGUIもここにぶら下げる

2. **アプリケーション層（UseCase / Service）**

   * 「ローカルフォルダを変換する」「Blobコンテナを同期する」といった**ユースケース単位**のサービス
   * ジョブ管理（対象ファイル列挙 → 1件ずつ変換 → 結果ログ）

3. **インフラ層（Infra / Adapter）**

   * MarkItDown＋DocInt をラップするクラス
   * ローカルファイル入出力
   * Azure Blob 入出力
   * 設定ロード（env / configファイル）
   * ロギング

**思想としては「Hexagonal / Ports & Adapters」に近い形**にしておくと、
将来「BlobじゃなくてSharePoint」「S3にも書きたい」などが出ても、アダプタを差し替えるだけで済みます。

---

## 3. モジュール構成イメージ

Pythonパッケージとして：

```text
app_root/
  app.py                  # CLIエントリーポイント

  config/
    settings.py           # 設定モデル＋env/yaml読み込み

  core/
    converter_service.py  # ドキュメント変換のユースケース層
    models.py             # DocumentJob, Result など

  infra/
    markitdown_client.py  # MarkItDown＋DocIntのラッパー
    local_fs_repo.py      # ローカルファイルの入出力
    blob_repo.py          # Azure Blob入出力
    logging_config.py     # ログ設定

  ui/
    cli.py                # CLIコマンド定義（click/typerなど）
    # 将来 web_ui.py や gui.py を足してもOK
```

### 3-1. 設定（config/settings.py）

```python
from pydantic import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Doc Intelligence
    docintel_endpoint: str
    docintel_key: str
    docintel_file_types: List[str] = [".pdf", ".tif", ".tiff", ".png", ".jpg", ".jpeg"]
    docintel_api_version: str = "2024-11-30"

    # Azure Storage
    azure_storage_connection_string: str | None = None

    # ローカル用デフォルト
    local_default_input_dir: str = "./docs"
    local_default_output_dir: str = "./docs_md"

    class Config:
        env_prefix = ""   # DOCINTEL_ENDPOINT などそのまま読みたい
        env_file = ".env" # 必要なら

settings = Settings()
```

環境変数だけでなく `.env` / `settings.yaml` 等から読みたい場合は、
ここを少し拡張しても良いです。

### 3-2. MarkItDownクライアント（infra/markitdown_client.py）

```python
import io
from azure.core.credentials import AzureKeyCredential
from markitdown import MarkItDown

from config.settings import settings

class MarkitdownClient:
    def __init__(self):
        credential = AzureKeyCredential(settings.docintel_key)
        self._md = MarkItDown(
            docintel_endpoint=settings.docintel_endpoint,
            docintel_credential=credential,
            docintel_file_types=settings.docintel_file_types,
            docintel_api_version=settings.docintel_api_version,
        )

    def convert_path(self, path: str) -> str:
        """ローカルパスのファイルをMarkdown文字列に変換"""
        result = self._md.convert(path)
        return result.text_content

    def convert_bytes(self, data: bytes, blob_name: str | None = None) -> str:
        """バイト列をMarkdown文字列に変換（Blobなど向け）"""
        stream = io.BytesIO(data)
        result = self._md.convert(stream, blob_name=blob_name)
        return result.text_content
```

ここを1箇所に閉じ込めることで、

* DocIntelのAPIバージョン変更
* LLM連携（後で追加したくなったとき）

なども、このファイルだけいじれば済みます。

### 3-3. ローカルFS用リポジトリ（infra/local_fs_repo.py）

```python
from pathlib import Path
from typing import Iterable

class LocalFSRepository:
    def __init__(self, root: str):
        self.root = Path(root)

    def iter_target_files(self, exts: set[str]) -> Iterable[Path]:
        for path in self.root.rglob("*"):
            if path.is_file() and path.suffix.lower() in exts:
                yield path

    def write_markdown(self, src_path: Path, output_root: Path | None = None) -> Path:
        if output_root is None:
            dst = src_path.with_suffix(".md")
        else:
            rel = src_path.relative_to(self.root)
            dst = output_root / rel.with_suffix(".md")
            dst.parent.mkdir(parents=True, exist_ok=True)
        return dst
```

Markdownの実体を書き込む処理は、アプリケーション層で呼び出す感じに。

### 3-4. Blob用リポジトリ（infra/blob_repo.py）

```python
from pathlib import PurePosixPath
from typing import Iterable
from azure.storage.blob import BlobServiceClient

from config.settings import settings

class BlobRepository:
    def __init__(self, src_container: str, dst_container: str):
        service = BlobServiceClient.from_connection_string(
            settings.azure_storage_connection_string
        )
        self.src = service.get_container_client(src_container)
        self.dst = service.get_container_client(dst_container)
        try:
            self.dst.create_container()
        except Exception:
            pass

    def iter_target_blobs(self, exts: set[str]) -> Iterable[str]:
        for blob in self.src.list_blobs():
            path = PurePosixPath(blob.name)
            if path.suffix.lower() in exts:
                yield blob.name

    def download_blob_bytes(self, blob_name: str) -> bytes:
        return self.src.download_blob(blob_name).readall()

    def blob_exists(self, blob_name: str) -> bool:
        try:
            self.dst.get_blob_client(blob_name).get_blob_properties()
            return True
        except Exception:
            return False

    def upload_markdown(self, src_blob_name: str) -> str:
        src_path = PurePosixPath(src_blob_name)
        md_name = src_path.with_suffix(".md").as_posix()
        return md_name
```

実際のアップロードはアプリケーション層で行う方が責務分離としてはきれいですが、
ここにまとめてもOKです。

---

## 4. アプリケーション層：変換ユースケース

### 4-1. モデル（core/models.py）

```python
from dataclasses import dataclass

@dataclass
class ConversionResult:
    source: str
    dest: str
    success: bool
    error: str | None = None
```

### 4-2. ローカル変換サービス（core/converter_service.py）

```python
from pathlib import Path
from typing import Iterable

from infra.markitdown_client import MarkitdownClient
from infra.local_fs_repo import LocalFSRepository
from core.models import ConversionResult

class LocalConversionService:
    def __init__(self, input_root: str, output_root: str | None = None):
        self.repo = LocalFSRepository(input_root)
        self.output_root = Path(output_root) if output_root else None
        self.md_client = MarkitdownClient()

    def convert_folder(self, target_exts: set[str]) -> Iterable[ConversionResult]:
        for src in self.repo.iter_target_files(target_exts):
            try:
                markdown = self.md_client.convert_path(str(src))
                dst = self.repo.write_markdown(src, self.output_root)
                dst.write_text(markdown, encoding="utf-8")
                yield ConversionResult(str(src), str(dst), True)
            except Exception as e:
                yield ConversionResult(str(src), "", False, error=str(e))
```

### 4-3. Blob変換サービス

```python
from typing import Iterable

from infra.markitdown_client import MarkitdownClient
from infra.blob_repo import BlobRepository
from core.models import ConversionResult

class BlobConversionService:
    def __init__(self, src_container: str, dst_container: str):
        self.repo = BlobRepository(src_container, dst_container)
        self.md_client = MarkitdownClient()

    def convert_container(self, target_exts: set[str]) -> Iterable[ConversionResult]:
        for blob_name in self.repo.iter_target_blobs(target_exts):
            try:
                src_bytes = self.repo.download_blob_bytes(blob_name)
                markdown = self.md_client.convert_bytes(src_bytes, blob_name=blob_name)

                md_blob_name = self.repo.upload_markdown(blob_name)
                if self.repo.blob_exists(md_blob_name):
                    yield ConversionResult(blob_name, md_blob_name, True, error="already exists, skipped")
                    continue

                self.repo.dst.upload_blob(
                    name=md_blob_name,
                    data=markdown.encode("utf-8"),
                    overwrite=True,
                    content_type="text/markdown; charset=utf-8",
                )
                yield ConversionResult(blob_name, md_blob_name, True)
            except Exception as e:
                yield ConversionResult(blob_name, "", False, error=str(e))
```

ここまで作れば、

* ローカルでもBlobでも**同じパターンでジョブを実行**できるようになります。

---

## 5. UI層：CLIデザイン

`click` or `typer` を使って、こんな感じのCLIにするのが分かりやすいです：

```bash
# ローカル変換
docconv local folder --input ./docs --output ./docs_md --ext .pdf .docx .pptx

# 単一ファイル
docconv local file ./docs/a.pdf

# Blob変換
docconv blob sync --src-container docs --dst-container docs-md --ext .pdf .png .docx
```

ざっくり `typer` の例：

```python
# ui/cli.py
import typer
from core.converter_service import LocalConversionService, BlobConversionService

app = typer.Typer()

@app.command()
def local_folder(
    input: str = "./docs",
    output: str = "./docs_md",
    exts: list[str] = typer.Option([".pdf", ".docx", ".pptx", ".xlsx"]),
):
    service = LocalConversionService(input_root=input, output_root=output)
    for result in service.convert_folder(set(exts)):
        if result.success:
            typer.echo(f"[OK] {result.source} -> {result.dest}")
        else:
            typer.echo(f"[NG] {result.source}: {result.error}")

@app.command()
def blob_sync(
    src_container: str,
    dst_container: str,
    exts: list[str] = typer.Option([".pdf", ".docx", ".pptx", ".xlsx"]),
):
    service = BlobConversionService(src_container, dst_container)
    for result in service.convert_container(set(exts)):
        if result.success:
            typer.echo(f"[OK] {result.source} -> {result.dest} ({result.error or ''})")
        else:
            typer.echo(f"[NG] {result.source}: {result.error}")

if __name__ == "__main__":
    app()
```

`pyinstaller` 等でバイナリにまとめれば、
エンドユーザーには「コマンド1本で変換できるローカルアプリ」として配布できます。

---

## 6. 将来の拡張を見据えた注意点

ここは少し厳しめに。

1. **最初からGUIに凝らない方がいい**
   本質は「変換パイプライン」の品質と運用性。
   GUIはコアロジックが安定してからで十分。

2. **DocIntのコスト管理を設計段階で意識する**

   * docintel_file_types で対象拡張子を絞る
   * リトライ回数・タイムアウト・並列数を設定
   * 失敗ファイルだけを再実行する仕組み（ログ駆動）

3. **設定をベタ書きしない**

   * エンドポイント・キーをコードに埋めると運用が詰みます。
   * env / .env / yaml のどれで持つかを最初に決めておく。

4. **ファイル名ルールを最初に決める**

   * 元と同じパス ＋ `.md` にするのか
   * 別フォルダ・別コンテナにまとめるのか
   * 日本語ファイル名・長いパスにどう対応するか

設計段階でここを曖昧にすると、後からの整理コストがかなり痛いです。

---

## 7. まとめ

* コアは **MarkItDown＋DocIntをラップした小さなクラス**。
* その上に

  * ローカル変換サービス
  * Blob変換サービス
* それらを叩く CLI を載せる三層構造にしておくと、
  将来 GUI や Azure Functions へも**ほぼそのまま移植できる設計**になります。

つまり、「変換エンジン」と「I/O（ローカル / Blob / 将来のS3等）」をきれいに分離しておけば、
今後の拡張や社内展開で自分の首を締めずに済みます。
