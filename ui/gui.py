import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
from pathlib import Path
import logging

from config.settings import settings
from core.converter_service import LocalConversionService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MarkItDownGUI:
    """MarkItDown GUI アプリケーション"""

    def __init__(self, root):
        self.root = root
        self.root.title("MarkItDown 変換ツール")
        self.root.geometry("800x600")

        self.setup_ui()
        self.conversion_running = False

    def setup_ui(self):
        """UI構築"""
        # メインフレーム
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # タイトル
        title = ttk.Label(main_frame, text="MarkItDown + Document Intelligence",
                         font=('Arial', 14, 'bold'))
        title.grid(row=0, column=0, columnspan=3, pady=10)

        # モード選択
        mode_frame = ttk.LabelFrame(main_frame, text="変換モード", padding="10")
        mode_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        self.mode_var = tk.StringVar(value="file")
        ttk.Radiobutton(mode_frame, text="単一ファイル", variable=self.mode_var,
                       value="file", command=self.on_mode_change).grid(row=0, column=0, padx=5)
        ttk.Radiobutton(mode_frame, text="フォルダ一括", variable=self.mode_var,
                       value="folder", command=self.on_mode_change).grid(row=0, column=1, padx=5)

        # 入力パス
        ttk.Label(main_frame, text="入力:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.input_path = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.input_path, width=50).grid(
            row=2, column=1, sticky=(tk.W, tk.E), pady=5)
        self.input_btn = ttk.Button(main_frame, text="参照", command=self.browse_input)
        self.input_btn.grid(row=2, column=2, padx=5, pady=5)

        # 出力パス
        ttk.Label(main_frame, text="出力:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.output_path = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.output_path, width=50).grid(
            row=3, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="参照", command=self.browse_output).grid(
            row=3, column=2, padx=5, pady=5)

        # 拡張子設定（フォルダモード用）
        self.ext_frame = ttk.LabelFrame(main_frame, text="対象拡張子", padding="10")
        self.ext_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        self.ext_vars = {}
        extensions = ['.pdf', '.docx', '.pptx', '.xlsx', '.png', '.jpg', '.jpeg', '.tif', '.tiff']
        for i, ext in enumerate(extensions):
            var = tk.BooleanVar(value=(ext in ['.pdf', '.docx', '.pptx', '.xlsx']))
            self.ext_vars[ext] = var
            ttk.Checkbutton(self.ext_frame, text=ext, variable=var).grid(
                row=i//5, column=i%5, sticky=tk.W, padx=5)

        # OCR設定
        ocr_frame = ttk.LabelFrame(main_frame, text="OCR設定（PDF・画像）", padding="10")
        ocr_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        self.use_ocr_var = tk.BooleanVar(value=settings.docintel_enabled)
        ttk.Checkbutton(ocr_frame, text="Azure Document Intelligence を使用（OCR有効）",
                       variable=self.use_ocr_var).pack(anchor=tk.W, padx=5, pady=5)

        self.extract_figures_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(ocr_frame, text="図形を抽出してMarkdownに埋め込む",
                       variable=self.extract_figures_var).pack(anchor=tk.W, padx=5, pady=5)
        ttk.Label(ocr_frame, text="※無効時はMarkItDown標準変換のみ使用",
                 font=('Arial', 9), foreground='gray').pack(anchor=tk.W, padx=20)

        # 変換ボタン
        self.convert_btn = ttk.Button(main_frame, text="変換開始", command=self.start_conversion)
        self.convert_btn.grid(row=6, column=0, columnspan=3, pady=20)

        # プログレスバー
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        # ログ表示
        log_frame = ttk.LabelFrame(main_frame, text="ログ", padding="10")
        log_frame.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        main_frame.rowconfigure(8, weight=1)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # 初期状態設定
        self.on_mode_change()

    def on_mode_change(self):
        """モード変更時の処理"""
        if self.mode_var.get() == "file":
            self.ext_frame.grid_remove()
            self.output_path.set("")
        else:
            self.ext_frame.grid()
            self.output_path.set(settings.local_default_output_dir)

    def browse_input(self):
        """入力パス選択"""
        if self.mode_var.get() == "file":
            path = filedialog.askopenfilename(
                title="変換するファイルを選択",
                filetypes=[
                    ("全対応形式", "*.pdf *.docx *.pptx *.xlsx *.png *.jpg *.jpeg *.tif *.tiff"),
                    ("PDF", "*.pdf"),
                    ("Word", "*.docx"),
                    ("PowerPoint", "*.pptx"),
                    ("Excel", "*.xlsx"),
                    ("画像", "*.png *.jpg *.jpeg *.tif *.tiff"),
                    ("全ファイル", "*.*")
                ]
            )
        else:
            path = filedialog.askdirectory(title="変換するフォルダを選択")

        if path:
            self.input_path.set(path)

    def browse_output(self):
        """出力パス選択"""
        if self.mode_var.get() == "file":
            path = filedialog.asksaveasfilename(
                title="出力ファイル名を指定",
                defaultextension=".md",
                filetypes=[("Markdown", "*.md"), ("全ファイル", "*.*")]
            )
        else:
            path = filedialog.askdirectory(title="出力フォルダを選択")

        if path:
            self.output_path.set(path)

    def log(self, message):
        """ログ出力"""
        self.log_text.configure(state='normal')
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state='disabled')

    def start_conversion(self):
        """変換開始"""
        if self.conversion_running:
            return

        input_p = self.input_path.get()
        if not input_p:
            messagebox.showerror("エラー", "入力パスを指定してください")
            return

        # バリデーション
        use_ocr = self.use_ocr_var.get()
        try:
            settings.validate(require_docintel=use_ocr)
        except ValueError as e:
            messagebox.showerror("設定エラー", str(e))
            return

        self.conversion_running = True
        self.convert_btn.configure(state='disabled')
        self.progress.start()
        self.log_text.configure(state='normal')
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state='disabled')

        # 別スレッドで変換実行
        thread = threading.Thread(target=self.run_conversion, daemon=True)
        thread.start()

    def run_conversion(self):
        """変換実行（別スレッド）"""
        try:
            if self.mode_var.get() == "file":
                self.convert_file()
            else:
                self.convert_folder()
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("エラー", str(e)))
        finally:
            self.root.after(0, self.conversion_complete)

    def convert_file(self):
        """単一ファイル変換"""
        input_p = Path(self.input_path.get())
        output_p = self.output_path.get()

        if not output_p:
            output_p = str(input_p.with_suffix('.md'))

        output_path = Path(output_p)

        self.root.after(0, lambda: self.log(f"変換開始: {input_p}"))

        use_ocr = self.use_ocr_var.get()
        extract_figures = self.extract_figures_var.get()
        service = LocalConversionService(
            str(input_p.parent),
            str(output_path.parent) if output_path.parent != input_p.parent else None,
            use_ocr=use_ocr,
            extract_figures=extract_figures
        )
        result = service.convert_file(input_p)

        if result.success:
            self.root.after(0, lambda: self.log(f"[成功] {result.source} -> {result.dest}"))
            self.root.after(0, lambda: messagebox.showinfo("完了", "変換が完了しました"))
        else:
            self.root.after(0, lambda: self.log(f"[失敗] {result.source}: {result.error}"))
            self.root.after(0, lambda: messagebox.showerror("エラー", f"変換失敗: {result.error}"))

    def convert_folder(self):
        """フォルダ一括変換"""
        input_dir = self.input_path.get()
        output_dir = self.output_path.get() or settings.local_default_output_dir

        # 選択された拡張子
        exts = {ext for ext, var in self.ext_vars.items() if var.get()}

        if not exts:
            self.root.after(0, lambda: messagebox.showerror("エラー", "対象拡張子を選択してください"))
            return

        use_ocr = self.use_ocr_var.get()
        extract_figures = self.extract_figures_var.get()
        ocr_status = "有効" if use_ocr else "無効"
        figures_status = "有効" if extract_figures else "無効"

        self.root.after(0, lambda: self.log(f"フォルダ変換開始: {input_dir}"))
        self.root.after(0, lambda: self.log(f"出力先: {output_dir}"))
        self.root.after(0, lambda: self.log(f"対象拡張子: {', '.join(exts)}"))
        self.root.after(0, lambda: self.log(f"OCR: {ocr_status}, 図形抽出: {figures_status}"))

        service = LocalConversionService(input_dir, output_dir, use_ocr=use_ocr, extract_figures=extract_figures)

        success_count = 0
        failure_count = 0
        skip_count = 0

        for result in service.convert_folder(exts):
            if result.success:
                if result.error:
                    self.root.after(0, lambda r=result: self.log(f"[スキップ] {r.source}: {r.error}"))
                    skip_count += 1
                else:
                    self.root.after(0, lambda r=result: self.log(f"[成功] {r.source} -> {r.dest}"))
                    success_count += 1
            else:
                self.root.after(0, lambda r=result: self.log(f"[失敗] {r.source}: {r.error}"))
                failure_count += 1

        summary = f"完了 - 成功: {success_count}, スキップ: {skip_count}, 失敗: {failure_count}"
        self.root.after(0, lambda: self.log(summary))
        self.root.after(0, lambda: messagebox.showinfo("完了", summary))

    def conversion_complete(self):
        """変換完了処理"""
        self.conversion_running = False
        self.convert_btn.configure(state='normal')
        self.progress.stop()


def main():
    root = tk.Tk()
    app = MarkItDownGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
