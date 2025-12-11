import click
import logging
from pathlib import Path

from config.settings import settings
from core.converter_service import LocalConversionService

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


@click.group()
def cli():
    """MarkItDown + Document Intelligence 変換ツール"""
    pass


@cli.group()
def local():
    """ローカルファイル変換"""
    pass


@local.command()
@click.argument('input_path', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), help='出力先パス')
@click.option('--use-ocr/--no-ocr', default=None, help='OCR使用（デフォルト: 設定ファイル）')
@click.option('--extract-figures/--no-extract-figures', default=False, help='図形抽出')
def file(input_path: str, output: str, use_ocr: bool, extract_figures: bool):
    """単一ファイル変換"""
    input_file = Path(input_path)
    output_root = Path(output).parent if output else None

    service = LocalConversionService(
        str(input_file.parent),
        str(output_root) if output_root else None,
        use_ocr=use_ocr,
        extract_figures=extract_figures
    )
    result = service.convert_file(input_file)

    if result.success:
        click.echo(f"[OK] {result.source} -> {result.dest}")
    else:
        click.echo(f"[NG] {result.source}: {result.error}", err=True)


@local.command()
@click.option('--input', '-i', default=None, help=f'入力ディレクトリ（デフォルト: {settings.local_default_input_dir}）')
@click.option('--output', '-o', default=None, help=f'出力ディレクトリ（デフォルト: {settings.local_default_output_dir}）')
@click.option('--ext', '-e', multiple=True, default=['.pdf', '.docx', '.pptx', '.xlsx'], help='対象拡張子')
@click.option('--use-ocr/--no-ocr', default=None, help='OCR使用（デフォルト: 設定ファイル）')
@click.option('--extract-figures/--no-extract-figures', default=False, help='図形抽出')
def folder(input: str, output: str, ext: tuple, use_ocr: bool, extract_figures: bool):
    """フォルダ一括変換"""
    input_dir = input or settings.local_default_input_dir
    output_dir = output or settings.local_default_output_dir

    service = LocalConversionService(input_dir, output_dir, use_ocr=use_ocr, extract_figures=extract_figures)
    exts = set(ext)

    success_count = 0
    failure_count = 0

    for result in service.convert_folder(exts):
        if result.success:
            if result.error:
                click.echo(f"[SKIP] {result.source}: {result.error}")
            else:
                click.echo(f"[OK] {result.source} -> {result.dest}")
                success_count += 1
        else:
            click.echo(f"[NG] {result.source}: {result.error}", err=True)
            failure_count += 1

    click.echo(f"\n完了: 成功={success_count}, 失敗={failure_count}")


if __name__ == '__main__':
    cli()
