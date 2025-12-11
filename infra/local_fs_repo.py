from pathlib import Path
from typing import Iterable, Set


class LocalFSRepository:
    """ローカルファイルシステム操作"""

    def __init__(self, root: str):
        self.root = Path(root)

    def iter_target_files(self, exts: Set[str]) -> Iterable[Path]:
        """対象拡張子のファイルを列挙"""
        for path in self.root.rglob("*"):
            if path.is_file() and path.suffix.lower() in exts:
                yield path

    def get_output_path(self, src_path: Path, output_root: Path = None) -> Path:
        """Markdown出力パス生成"""
        if output_root is None:
            dst = src_path.with_suffix(".md")
        else:
            rel = src_path.relative_to(self.root)
            dst = output_root / rel.with_suffix(".md")
            dst.parent.mkdir(parents=True, exist_ok=True)
        return dst
