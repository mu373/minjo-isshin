"""Build the historical, partially proofread OCR draft of 民情一新."""
import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from recognize import PAGES
TITLES = {
    7: '扉', 9: '目錄', 10: '目錄（續）', 11: '緒言', 29: '第一章', 45: '第二章',
    63: '第三章', 82: '第四章', 118: '第五章', 171: '奧付', 173: '福澤氏藏版書目',
    174: '福澤氏藏版書目（續）',
}
HEADER = """民情一新　福澤諭吉著　明治十二年八月出版

底本　慶應義塾大学メディアセンター「デジタルで読む福澤諭吉」
https://dcollections.lib.keio.ac.jp/ja/fukuzawa/a31/95
原本画像（PDF） https://iiif.lib.keio.ac.jp/FKZ/F7-A31/pdf/F7-A31.pdf

凡例　【 】内は照合用の見出し。PDFの先頭を第1コマと数えた。本文は原則として原本の縦一行を横一行に移した。判別した割注は〔 〕で囲んだ。表と書目は項目ごとに改行し、空白と中黒で区切った。旧字体・異体字や濁点の読み取りには揺れがある。NDLOCR-Liteによる認識に部分的な目視校正を加えた。表紙、見返し、白紙、蔵書印、整理ラベルは省略した。"""


def read_lines(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    width = data['imginfo']['img_width']
    lines = []
    for item in data['contents'][0]:
        box = item['boundingBox']
        center = (box[0][0] + box[2][0]) / (2 * width)
        # Exclude the running page number and the facing leaf at the scan edges.
        if .115 < center < .895:
            lines.append((center, item['text']))
    if not lines:
        raise ValueError(f'{path.name}: 本文の認識行がありません')
    return lines


def raw_text(directory):
    frames = []
    for page in PAGES:
        path = directory / f'page-{page:03}.json'
        lines = json.loads(path.read_text(encoding='utf-8'))['contents'][0]
        frames.append(f'【PDF第{page}コマ】\n' + '\n'.join(line['text'] for line in lines))
    return '\n\n'.join(frames) + '\n'


def inspect(directory):
    for page in range(11, 171):
        rows = read_lines(directory / f'page-{page:03}.json')
        columns = []
        for center, text in sorted(rows, reverse=True):
            if not columns or columns[-1] - center > .045:
                columns.append(center)
        if len(rows) != 10 or len(columns) != 10 or any(not text for _, text in rows):
            short = ' / '.join(text[:11] for _, text in rows if len(text) < 22)
            print(f'{page:03}　{len(columns)}列　{len(rows)}認識行　{short}')


def assemble(directory, corrections):
    records = [HEADER]
    for page in PAGES:
        key = str(page)
        if key in corrections['pages']:
            lines = corrections['pages'][key]
        else:
            lines = [text for _, text in read_lines(directory / f'page-{page:03}.json')]
            # Apply from the end so offsets always refer to the original recognized lines.
            for edit in reversed(corrections['edits'].get(key, [])):
                start = edit['offset']
                end = start + len(edit['before'])
                if lines[start:end] != edit['before']:
                    raise ValueError(f'PDF第{page}コマ、認識行{start + 1}: '
                                     'OCR結果と補正前の文字列が一致しません')
                lines[start:end] = edit['after']
        label = [f'PDF第{page}コマ']
        if 11 <= page <= 170:
            label.append(f'原本{page - 10}頁')
        if page in TITLES:
            label.append(TITLES[page])
        records.append('【' + '　'.join(label) + '】\n' + '\n'.join(lines))
    return '\n\n'.join(records) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path, help='recognize.py で指定した作業ディレクトリ')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--raw', action='store_true', help='認識行を補正せずに連結する')
    modes.add_argument('--inspect', action='store_true', help='列数・認識行数の点検のみ実行')
    args = parser.parse_args()
    directory = args.work / 'json'
    if args.inspect:
        inspect(directory)
    else:
        if args.raw:
            draft = raw_text(directory)
            output = args.work / 'minjo_isshin_ocr_raw.txt'
        else:
            data = Path(__file__).with_name('corrections.json')
            draft = assemble(directory, json.loads(data.read_text(encoding='utf-8')))
            output = args.work / 'ocr-draft.txt'
        with NamedTemporaryFile(dir=args.work, mode='w', encoding='utf-8', delete=False) as file:
            file.write(draft)
        Path(file.name).replace(output)
        print(output)
