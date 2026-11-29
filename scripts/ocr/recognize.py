"""Render and recognize the printed pages of the Keio edition of 民情一新."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PAGES = (7, 9, 10, *range(11, 172), 173, 174)
BATCH_SIZE = 8


def recognize(pdf, engine, work):
    if not pdf.is_file() or not engine.is_file():
        raise ValueError('原本PDFと NDLOCR-Lite の src/ocr.py を指定してください')
    directory = work / 'json'
    directory.mkdir(parents=True, exist_ok=True)
    # A changed PDF needs fresh results even if its page filenames are identical.
    fingerprint = work / 'source.sha256'
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    try:
        with fingerprint.open('x', encoding='ascii') as file:
            file.write(digest + '\n')
    except FileExistsError:
        if fingerprint.read_text(encoding='ascii').strip() != digest:
            raise ValueError('原本PDFが異なります。別の作業ディレクトリを指定してください')
    missing = [page for page in PAGES
               if not (directory / f'page-{page:03}.json').exists()]
    for index in range(0, len(missing), BATCH_SIZE):
        batch = missing[index:index + BATCH_SIZE]
        with TemporaryDirectory(dir=work) as temp:
            images = Path(temp) / 'images'
            output = Path(temp) / 'output'
            images.mkdir()
            for page in batch:
                subprocess.run(['pdftoppm', '-f', str(page), '-l', str(page), '-scale-to',
                                '1800', '-jpeg', str(pdf), str(images / 'page')], check=True)
            subprocess.run([sys.executable, str(engine), '--sourcedir', str(images),
                            '--output', str(output), '--json-only'], check=True)
            for page in batch:
                result = output / f'page-{page:03}.json'
                data = json.loads(result.read_text(encoding='utf-8'))
                if not data['contents'][0] or data['imginfo']['img_name'] != result.with_suffix('.jpg').name:
                    raise ValueError(f'OCR出力を確認してください: {result.name}')
                # The engine records the private, temporary input path. Keep only the image name.
                data['imginfo']['img_path'] = data['imginfo']['img_name']
                result.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
                result.replace(directory / result.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('engine', type=Path, help='NDLOCR-Lite の src/ocr.py')
    parser.add_argument('work', type=Path, help='この版専用の作業ディレクトリ')
    args = parser.parse_args()
    recognize(args.pdf, args.engine, args.work)
