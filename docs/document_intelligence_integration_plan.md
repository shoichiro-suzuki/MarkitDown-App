了解、パターンAに一本化して設計を整理し直します。
**「MarkItDownをフロントに置き、必要なときだけ裏で Azure Document Intelligence を呼んでOCR＋Markdown化」**という方針です。

---

## 1. パターンAのゴールと全体像

やりたいことを一言でまとめると：

* **共通の変換エンジン：MarkItDown**

  * Office / テキスト系 → MarkItDownの標準コンバータでMarkdown化
  * PDF・画像PDF・画像ファイルなど → **MarkItDown内から Azure Document Intelligence を叩いて OCR＋レイアウト解析 → Markdown**

* 用途1：
  ローカルのドキュメント → Markdown にしてローカルに `.md` 保存

* 用途2：
  Azure Blob 上のドキュメント → ダウンロード → MarkItDown＋DocIntel で Markdown → 別コンテナ（or 別パス）に `.md` としてアップロード

### アーキテクチャ（ざっくり図）

**用途1：ローカル**

```text
[ローカルフォルダのファイル群]
        │
        ▼
Pythonスクリプト
  └─ MarkItDown(docintel付き)
        │      ├ Office, txt → MarkItDown標準変換
        │      └ PDF, 画像 → Azure Document Intelligence (prebuilt-layout + Markdown)
        ▼
[Markdown文字列]
        ▼
ローカル .md ファイルとして保存
```

**用途2：Blob**

```text
Azure Blob (original コンテナ)
        │  download_blob()
        ▼
Pythonスクリプト
  └─ MarkItDown(docintel付き)
        │
        ▼
[Markdown文字列]
        │  upload_blob()
        ▼
Azure Blob (markdown コンテナ)
```

---

## 2. 共通セットアップ（MarkItDown + Azure Document Intelligence）

### 2-1. Python 環境とライブラリ

* Python 3.10 以上が必要（MarkItDown公式）([GitHub][1])
* 仮想環境を作るのが無難：

```bash
python -m venv .venv
source .venv/bin/activate  # Windowsなら .venv\Scripts\activate
```

* ライブラリ（最低限）：

```bash
# MarkItDown + PDF/Office + Document Intelligence
pip install "markitdown[all]"      # 迷ったら全部入り
# または必要最低限
# pip install "markitdown[pdf,docx,pptx,xlsx,az-doc-intel]"

# Blob 用（用途2）
pip install azure-storage-blob
```

MarkItDownのオプション依存グループに `[az-doc-intel]` があり、Azure Document Intelligenceとの連携用ライブラリが入ります。([GitHub][1])

### 2-2. Azure Document Intelligence リソース

1. Azure Portal で **Azure AI Document Intelligence (旧 Form Recognizer)** を作成
2. 以下を取得

   * **エンドポイント URL**（例：`https://<your-resource>.cognitiveservices.azure.com/`）
   * **キー**（Key1 または Key2）

Document Intelligence の Layout API は `output_content_format="markdown"` を指定すると、
段落・見出し・表・図・数式などを保持したMarkdownを返す機能を持っています。([Microsoft Learn][2])

### 2-3. 環境変数の整理（おすすめ）

ローカルでもサーバでも同じ形で持てるよう、下のようにしておくとスッキリします：

```bash
export DOCINTEL_ENDPOINT="https://<your-resource>.cognitiveservices.azure.com/"
export DOCINTEL_KEY="xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
export AZURE_STORAGE_CONNECTION_STRING="DefaultEndpointsProtocol=...;AccountName=...;AccountKey=...;"
```

---

## 3. MarkItDown + Azure Document Intelligence のコア設定

MarkItDown の Python API では、コンストラクタに `docintel_*` を渡すと、
指定した拡張子に対して Azure Document Intelligence を使うようにできます。([DeepWiki][3])

```python
import os
from azure.core.credentials import AzureKeyCredential
from markitdown import MarkItDown

def create_markitdown_with_docintel() -> MarkItDown:
    endpoint = os.environ["DOCINTEL_ENDPOINT"]
    key = os.environ["DOCINTEL_KEY"]

    credential = AzureKeyCredential(key)

    md = MarkItDown(
        # Doc Intelligence の設定
        docintel_endpoint=endpoint,
        docintel_credential=credential,
        # DocIntel を使う拡張子を限定（コスト削減＆速度）
        docintel_file_types=[".pdf", ".tif", ".tiff", ".png", ".jpg", ".jpeg"],
        # Foundry系エンドポイントと相性の良いバージョン（Issueでも推奨）:contentReference[oaicite:4]{index=4}
        docintel_api_version="2024-11-30",
        # 必要なら plugins, LLM などもここに追加
    )
    return md
```

これで

```python
md = create_markitdown_with_docintel()
result = md.convert("sample.pdf")  # PDFなら裏でDocIntelが呼ばれる
text = result.text_content         # Markdown文字列
```

という形になります。([GitHub][1])

CLI派なら README にある形で：

```bash
markitdown path-to-file.pdf -o document.md -d -e "https://<your-resource>.cognitiveservices.azure.com/"
```

`-d` が Document Intelligence を使うフラグです。([GitHub][1])

---

## 4. 用途1：ローカルファイル → ローカルMarkdown保存

### 4-1. 単一ファイル用のシンプルスクリプト

```python
# local_to_md.py
import sys
from pathlib import Path
from create_md_with_docintel import create_markitdown_with_docintel  # 上で定義した関数

def convert_one(input_path: str, output_path: str | None = None):
    src = Path(input_path)
    if output_path is None:
        dst = src.with_suffix(".md")
    else:
        dst = Path(output_path)

    md = create_markitdown_with_docintel()
    result = md.convert(str(src))
    dst.write_text(result.text_content, encoding="utf-8")
    print(f"Converted: {src} -> {dst}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python local_to_md.py <input-file> [output-file]")
        sys.exit(1)

    in_file = sys.argv[1]
    out_file = sys.argv[2] if len(sys.argv) > 2 else None
    convert_one(in_file, out_file)
```

使い方：

```bash
python local_to_md.py invoice_scanned.pdf
python local_to_md.py design.docx design.md
```

* `.docx` や `.pptx` → MarkItDownの標準コンバータ
* `.pdf`（特にスキャン） → Document Intelligence の Layout モデルでOCR＋レイアウト保持 → Markdown

### 4-2. フォルダ一括変換

```python
# bulk_local_to_md.py
from pathlib import Path
from create_md_with_docintel import create_markitdown_with_docintel

TARGET_EXTS = {".pdf", ".docx", ".pptx", ".xlsx"}

def convert_folder(root: str):
    md = create_markitdown_with_docintel()
    root_path = Path(root)

    for path in root_path.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in TARGET_EXTS:
            continue

        dst = path.with_suffix(".md")
        if dst.exists():
            print(f"Skip (exists): {dst}")
            continue

        print(f"Converting: {path} -> {dst}")
        result = md.convert(str(path))
        dst.write_text(result.text_content, encoding="utf-8")

if __name__ == "__main__":
    convert_folder("docs")   # 例：./docs配下を全部変換
```

これで **用途1（ローカル→ローカル）** はほぼ完成です。

---

## 5. 用途2：Azure Blob 上のファイル → Markdown を別コンテナに保存

### 5-1. 前提

* Azure Storage アカウント＋コンテナ

  * 元ファイル：`src-container`
  * Markdown保存先：`dst-container`
* 接続文字列は `AZURE_STORAGE_CONNECTION_STRING` で環境変数化

### 5-2. 実装例

```python
# blob_to_md.py
import io
import os
from pathlib import PurePosixPath

from azure.storage.blob import BlobServiceClient
from create_md_with_docintel import create_markitdown_with_docintel

CONNECTION_STRING = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
SRC_CONTAINER = "docs-original"  # 元ファイル
DST_CONTAINER = "docs-md"        # Markdown保存先

TARGET_EXTS = {".pdf", ".tif", ".tiff", ".png", ".jpg", ".jpeg", ".docx", ".pptx", ".xlsx"}

def main():
    service = BlobServiceClient.from_connection_string(CONNECTION_STRING)
    src = service.get_container_client(SRC_CONTAINER)
    dst = service.get_container_client(DST_CONTAINER)

    # コンテナが無ければ作成（既にあれば例外 → 無視）
    try:
        dst.create_container()
    except Exception:
        pass

    md = create_markitdown_with_docintel()

    for blob in src.list_blobs():
        path = PurePosixPath(blob.name)
        if path.suffix.lower() not in TARGET_EXTS:
            continue

        md_name = path.with_suffix(".md").as_posix()

        # 既にMarkdownがあるならスキップ（再処理コスト削減）
        try:
            dst.get_blob_client(md_name).get_blob_properties()
            print(f"Skip (already exists): {md_name}")
            continue
        except Exception:
            pass

        print(f"Converting Blob: {blob.name} -> {md_name}")

        data = src.download_blob(blob).readall()

        # BlobのデータをストリームとしてMarkItDownに渡す
        result = md.convert(io.BytesIO(data), blob_name=blob.name)
        markdown_bytes = result.text_content.encode("utf-8")

        dst.upload_blob(
            name=md_name,
            data=markdown_bytes,
            overwrite=True,
            content_type="text/markdown; charset=utf-8",
        )

if __name__ == "__main__":
    main()
```

ポイント：

* `md.convert(io.BytesIO(data), blob_name=blob.name)` とすることで、
  **ローカルファイルを作らず**にストリームから直接変換できます。([DeepWiki][3])
* `docintel_file_types` で PDF/画像だけをDocIntelに回すようにしているので、
  Word/Excel/PPTXはMarkItDown標準コンバータで処理され、コストを抑えられます。

---

## 6. 少し細かいところ（チューニング・仕様理解）

### 6-1. Document Intelligence の Markdown 出力の中身

Layout API の Markdown 出力は、以下のようにかなりリッチです：([Microsoft Learn][2])

* 段落：空行や改行を維持してテキストフローを保持
* 見出し：`#`〜`######` で階層構造を表現
* 表：Markdownテーブルではなく **HTMLテーブル**（`<table>`, `<tr>`, `<th>`, `<td>`）
* 図：`<figure>` / `<figcaption>` で囲まれたブロック
* 数式：LaTeX互換の `$...$` / `$$...$$`
* チェックボックス：☒ / ☐ のようなUnicode
* ページ番号・ヘッダー・フッター・改ページ：HTMLコメントとして保持（`<!-- PageHeader="..." -->` 等）

つまり「**RAG用の生Markdownとしてかなり整った構造**」が最初から手に入ります。

### 6-2. コスト・性能の考え方

* Document Intelligence は「ページ数課金」なので、
  すべてのファイルを無条件で DocIntel に投げるとコストが膨らみます。([note（ノート）][4])

* そのため、

  * **docintel_file_types** で PDF / 画像系だけを対象にする
  * シンプルなテキストPDFや Office 系は MarkItDown標準で十分、というルールにする

  …という分け方が現実的です。

* 大量の Blob を処理するときは、後で

  * 並列処理（`concurrent.futures` や Azure Functions / Container Apps）
  * 再実行用の「完了フラグ」（今回の例だと “Markdown Blob の存在” をフラグにしている）

  みたいな運用の工夫を入れる余地があります。

---

## 7. 全体まとめ

パターンAの実装としては、次の3ステップを押さえておけばOKです：

1. **MarkItDown + DocIntel を共通ユーティリティ関数として実装**

   * `create_markitdown_with_docintel()` で `docintel_endpoint / docintel_credential / docintel_file_types / docintel_api_version` をまとめる

2. **用途1（ローカル）**

   * `md.convert(path)` の結果 `result.text_content` をそのまま `.md` に書き出すスクリプトを作る
   * フォルダ一括変換＋拡張子フィルタ＋既存 `.md` スキップ

3. **用途2（Blob）**

   * Blob からバイト列取得 → `md.convert(io.BytesIO(data), blob_name=blob.name)`
   * 変換後 Markdown を別コンテナ/パスに `.md` としてアップロード

ここまで作ると、あとは

* RAG インデックスに食わせる
* ChatGPT / Claude のシステムに流す
* 社内ポータルから `.md` を閲覧・検索できるようにする

といった “上物” を載せるだけになるので、ドキュメント変換レイヤーとしてはかなり筋の良い土台になります。

[1]: https://github.com/microsoft/markitdown "GitHub - microsoft/markitdown: Python tool for converting files and office documents to Markdown."
[2]: https://learn.microsoft.com/ja-jp/azure/ai-services/document-intelligence/concept/markdown-elements?view=doc-intel-4.0.0 "ドキュメント インテリジェンスでサポートされている Markdown 要素 - Foundry Tools | Microsoft Learn"
[3]: https://deepwiki.com/codeboy-wyy/markitdown/4.2-python-api?utm_source=chatgpt.com "Python API | codeboy-wyy/markitdown | DeepWiki"
[4]: https://note.com/iwata9999/n/nf661b62575fa?utm_source=chatgpt.com "Azure AI Document Intelligenceを試す｜HJR@インフィニテック"
