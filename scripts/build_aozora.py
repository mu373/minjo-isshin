"""Generate the Aozora Bunko text and its Shift_JIS zip from the line-by-line OCR transcription."""
import argparse
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'transcription' / 'minjo_isshin_ocr.txt'
AOZORA = ROOT / 'transcription' / 'minjo_isshin_aozora.txt'
SJIS_ZIP = ROOT / 'transcription' / 'minjo_isshin_aozora_sjis.zip'
GAIJI = Path(__file__).resolve().with_name('sjis_gaiji.tsv')
HEADER = ['民情一新', '福澤諭吉']
FOOTER = ['', '', '底本：「民情一新」著者藏版、明治十二年八月出版',
          '所蔵：慶應義塾大学メディアセンター',
          '底本画像：https://dcollections.lib.keio.ac.jp/ja/fukuzawa/a31/95',
          '※部分校正した文字起こしをもとに作成。底本ページは照合用の注記。',
          '文字起こしの校訂・編集部分はCC0 1.0 Universalで公開する。']
EDITORIAL_HEADINGS = {'奧付': '奥付'}  # 原本に刷られていない見出し
PAGE = re.compile(r'【PDF第(\d+)コマ　(.+)】')
NUMBERED = re.compile(r'原本(\d+)頁(?:　(.+))?')


def pages(text):
    """Yield (koma, label, lines) for each 【…】 page; the preamble before the first page is skipped."""
    page = None
    for line in text.split('\n'):
        header = PAGE.fullmatch(line)
        if header:
            if page:
                yield page
            page = (int(header[1]), header[2], [])
        elif page:
            page[2].append(line)
    if page:
        yield page


def heading(line):
    return f'{line}［＃「{line}」は中見出し］'


def to_aozora(text):
    out = list(HEADER)
    paragraph = None
    marker = ''
    table = False  # 本文中の空行が表の始まりと終わりを示す（表はページをまたぐ）

    def flush():
        nonlocal paragraph
        if paragraph is not None:
            out.append(paragraph)
            paragraph = None

    def emit(line):
        nonlocal marker
        flush()
        out.append(marker + line)
        marker = ''

    for number, (koma, label, lines) in enumerate(pages(text)):
        while lines and lines[-1] == '':
            lines.pop()
        numbered = NUMBERED.fullmatch(label)
        marker = f'［＃底本{numbered[1]}ページ］' if numbered else f'［＃底本画像第{koma}コマ］'
        section = numbered[2] if numbered else (None if label.endswith('（續）') else label)
        if section and number:
            flush()
            out.append('［＃改ページ］')

        if not numbered:  # 扉・目録・奥付・書目は一行ずつ写す
            if section in EDITORIAL_HEADINGS:
                emit(heading(EDITORIAL_HEADINGS[section]))
            for line in lines:
                emit(heading(line) if line == section else line) if line else out.append('')
            continue

        if section:  # 章の扉: 見出しの行までを一行ずつ写す
            end = next(i for i, line in enumerate(lines) if line.endswith(section))
            for line in lines[:end]:
                emit(line)
            emit(heading(lines[end]))
            lines = lines[end + 1:]

        for line in lines:
            if not line:
                flush()
                out.append('')
                table = not table
            elif table:
                emit(line)
            elif line.startswith('　'):  # 段落の始まり
                flush()
                paragraph, marker = marker + line[1:], ''
            elif paragraph is None:
                raise ValueError(f'PDF第{koma}コマ: 段落の始まりに全角空白がない: {line}')
            else:
                paragraph, marker = paragraph + marker + line, ''
    flush()
    body = '\n'.join(out + FOOTER) + '\n'
    return body.replace('〔', '［＃割り注］').replace('〕', '［＃割り注終わり］')


def to_sjis(text):
    table = {}
    for row in GAIJI.read_text(encoding='utf-8').splitlines():
        if row and not row.startswith('#'):
            code, _, replacement = row.split('\t')
            table[chr(int(code[2:], 16))] = replacement
    out, missing = [], set()
    for char in text:
        if char in table:
            out.append(table[char])
        else:
            try:
                char.encode('cp932')
                out.append(char)
            except UnicodeEncodeError:
                missing.add(char)
    if missing:
        raise ValueError('sjis_gaiji.tsv に外字の表記がない: ' +
                         ' '.join(f'U+{ord(c):04X}({c})' for c in sorted(missing)))
    return ''.join(out).replace('\n', '\r\n').encode('cp932')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    aozora = to_aozora(SOURCE.read_text(encoding='utf-8'))
    sjis = to_sjis(aozora)
    AOZORA.write_text(aozora, encoding='utf-8')
    with ZipFile(SJIS_ZIP, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('minjo_isshin.txt', sjis)
    print(AOZORA)
    print(SJIS_ZIP)
