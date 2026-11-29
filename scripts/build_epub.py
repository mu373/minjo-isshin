"""Build the Japanese EPUB edition of 民情一新 from its UTF-8 Markdown manuscript."""
import argparse
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

CSS_PATH = Path(__file__).resolve().with_name('book.css')
COVER_PATH = CSS_PATH.parent.parent / 'original' / 'minjo_isshin_cover.jpg'
CONTAINER = '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="EPUB/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
SOURCE = 'https://dcollections.lib.keio.ac.jp/ja/fukuzawa/a31/95'
BOOK_ID = 'urn:uuid:d0895287-dd11-52ab-a0ac-c4a7cf26f918'
DIGITS = '〇一二三四五六七八九'


def integer(n):
    if n >= 10000:
        for power, unit in [(10**12, '兆'), (10**8, '億'), (10000, '万')]:
            if n >= power:
                high, low = divmod(n, power)
                return integer(high) + unit + (integer(low) if low else '')
    result = ''
    for power, unit in [(1000, '千'), (100, '百'), (10, '十'), (1, '')]:
        digit, n = divmod(n, power)
        if digit:
            result += ('' if digit == 1 and unit else DIGITS[digit]) + unit
    return result or '〇'


def vertical(text):
    def number(match):
        value = match[0].replace(',', '')
        if value.isdigit() and len(value) == 4 and text[match.end():].startswith('年'):
            return ''.join(DIGITS[int(c)] for c in value)
        whole, point, decimal = value.partition('.')
        fraction = '・' + ''.join(DIGITS[int(c)] for c in decimal) if point else ''
        return integer(int(whole)) + fraction
    text = re.sub(r'[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?', number, text)
    return re.sub(r'〔[^〔〕]+〕', r'<span class="annotation">\g<0></span>', escape(text))


def xhtml(title, body, prose=False, horizontal=False):
    direction = ' class="horizontal"' if horizontal else ''
    style = ' class="prose"' if prose else ''
    return (f'<html{direction} xmlns="http://www.w3.org/1999/xhtml" '
            'xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="ja" lang="ja">'
            f'<head><title>{escape(title)}</title><link rel="stylesheet" type="text/css" href="book.css"/>'
            f'</head><body{style}>{body}</body></html>')


def blocks(section):
    section = re.sub(r'^\[(?:原本|画像第)[^\]]*\]\(https://[^)]+#page=\d+\)$', '', section, flags=re.M)
    section = section.replace('各段落のリンクから該当する原本画像を開ける。', '')
    items = []
    for paragraph in re.split(r'\n\s*\n', section.strip()):
        if (items and not items[-1].startswith('|') and
                (items[-1].endswith('、') or items[-1].count('〔') > items[-1].count('〕'))):
            items[-1] += paragraph
        elif paragraph:
            items.append(paragraph)
    return items


def table_content(group):
    headers = None
    rows = []
    for block in group:
        lines = [[col.strip() for col in line.strip().strip('|').split('|')]
                 for line in block.splitlines()]
        if headers is None:
            headers = lines[0]
        if headers != lines[0] or not all(re.fullmatch(':?-+:?', c) for c in lines[1]):
            raise ValueError('表の見出しまたは区切り行を確認してください')
        for row in lines[2:]:
            if len(row) != len(headers):
                raise ValueError(f'表の列数が一致しません: {row}')
            rows.append('<tr>' + ''.join(f'<td>{escape(c)}</td>' for c in row) + '</tr>')
    captions = {'首相': '歴代英国首相の在職期間', '老中勝手方': '老中勝手方の在職期間'}
    caption = captions.get(headers[-1])
    head = ''.join(f'<th scope="col">{escape(c)}</th>' for c in headers)
    return ('<table>' + (f'<caption>{caption}</caption>' if caption else '') +
            f'<thead><tr>{head}</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')


def format_paragraph(text, literal):
    if text.startswith('### '):
        return f'<h2>{escape(text[4:])}</h2>'
    link = re.fullmatch(r'\[([^\]]+)\]\((https?://[^)]+)\)', text)
    if link:
        return f'<p><a href="{escape(link[2])}">{escape(link[1])}</a></p>'
    signature = '明治十二年七月七日、著者記す。'
    if text.endswith(signature) and text != signature:
        return format_paragraph(text[:-len(signature)], literal) + format_paragraph(signature, literal)
    style = ''
    if text == signature:
        style = ' class="signature"'
    elif text == '『民情一新』終わり。':
        style = ' class="ending"'
    elif text.startswith(('「','『','〔','（')):
        style = ' class="bracket"'
    return f'<p{style}>' + (escape(text) if literal else vertical(text)) + '</p>'


def build(source, output):
    md = source.read_text(encoding='utf-8')
    title, rest = md.split('\n', 1)
    if not title.startswith('# '):
        raise ValueError('書名を # 見出しで指定してください')
    title = title[2:]
    parts = re.split(r'^## (.+)\n', rest, flags=re.M)
    names = ['表題'] + parts[1::2]
    files = {
        'cover.jpg': COVER_PATH.read_bytes(),
        'cover.xhtml': xhtml('表紙', '<section epub:type="cover"><img class="cover" src="cover.jpg" '
                             'alt="福澤諭吉著『民情一新』全。明治十二年八月出版、著者蔵版。"/></section>', horizontal=True),
    }
    reading_order = ['cover.xhtml']
    nav = []
    section_map = {name.split('　')[0]: f'section-{i:02}.xhtml' for i, name in enumerate(names)}
    for i, (name, section) in enumerate(zip(names, parts[::2])):
        label = '目次' if name == '目録' else name
        filename = f'section-{i:02}.xhtml'
        nav.append(f'<li><a href="{filename}">{escape(label)}</a></li>')
        pages = []
        text = [f'<h1>{escape(title if i == 0 else label)}</h1>']
        paragraphs = blocks(section)
        if name == '目録':
            links = []
            for line in paragraphs:
                entry = re.sub(r'　\d+頁$', '', line)
                chapter, space, description = entry.partition('　')
                target = section_map[chapter]
                links.append(f'<li><a href="{target}"><span class="chapter-number">{escape(chapter)}</span>'
                             f'{space}{escape(description)}</a></li>')
            text = ['<nav class="contents">' + text[0] + '<ol>' + ''.join(links) + '</ol></nav>']
            paragraphs = []
        literal = False
        j = 0
        while j < len(paragraphs):
            para = paragraphs[j]
            if para.startswith('|'):
                start = j
                while j < len(paragraphs) and paragraphs[j].startswith('|'):
                    j += 1
                table = table_content(paragraphs[start:j])
                if name == '福澤氏蔵版書目' and len(text) == 1:
                    table = text.pop() + table
                if text:
                    pages.append((''.join(text), False))
                    text = []
                pages.append((table, True))
            else:
                if name == '奥付' and para.startswith('### '):
                    literal = True
                text.append(format_paragraph(para, literal))
                j += 1
        if text:
            pages.append((''.join(text), False))
        for k, (body, horizontal) in enumerate(pages):
            path = filename if not k else f'section-{i:02}-{k}.xhtml'
            files[path] = xhtml(label, body, name == '緒言' or name.startswith('第'), horizontal)
            reading_order.append(path)

    files['nav.xhtml'] = xhtml('目次', '<nav epub:type="toc"><h1>目次</h1><ol>' + ''.join(nav) + '</ol></nav>')
    mit = (CSS_PATH.parent.parent / 'LICENSE-MIT').read_text(encoding='utf-8')
    files['book.css'] = f'/*\n{mit}*/\n' + CSS_PATH.read_text(encoding='utf-8')
    manifest = ''.join(f'<item id="s{i}" href="{p}" media-type="application/xhtml+xml"/>'
                       for i, p in enumerate(reading_order))
    spine = ''.join(f'<itemref idref="s{i}"/>' for i in range(len(reading_order)))
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    files['book.opf'] = f'''<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="ja">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">{BOOK_ID}</dc:identifier>
<dc:title id="title">{escape(title)}</dc:title><meta refines="#title" property="file-as">ミンジョウ イッシン ゲンダイゴヤク</meta>
<dc:creator id="author">福澤諭吉</dc:creator><meta refines="#author" property="file-as">フクザワ ユキチ</meta>
<meta refines="#author" property="role" scheme="marc:relators">aut</meta>
<dc:language>ja</dc:language>
<dc:description>蒸気船・汽車、電信、印刷、郵便は、人々の暮らしだけでなく、政治をどう変えたのか。福澤諭吉が保守と進取のせめぎ合いをたどり、ロシアとイギリスを例に、平穏に政権を受け渡す道を論じた『民情一新』の現代語訳。</dc:description>
<dc:subject>文明論</dc:subject><dc:subject>政治思想</dc:subject><dc:subject>明治時代</dc:subject>
<dc:source>{SOURCE}</dc:source>
<dc:source>福澤諭吉『民情一新』、東京、著者蔵版、明治十二年（1879年）八月刊。慶應義塾大学所蔵（請求記号　福 31-5 著作）。</dc:source>
<dc:rights>現代語訳・訳注：CC0 1.0 Universal。スタイルシート：MIT。表紙：『民情一新』（慶應義塾大学メディアセンターデジタルコレクション）第7コマの扉をトリミング。</dc:rights>
<meta name="cover" content="cover-image"/><meta property="dcterms:modified">{stamp}</meta></metadata>
<manifest>{manifest}<item id="toc" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
<item id="cover-image" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>
<item id="css" href="book.css" media-type="text/css"/></manifest>
<spine page-progression-direction="rtl">{spine}</spine></package>'''
    with NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        with ZipFile(temp, 'w', compression=ZIP_DEFLATED) as archive:
            archive.writestr('mimetype', 'application/epub+zip', compress_type=ZIP_STORED)
            archive.writestr('META-INF/container.xml', CONTAINER)
            for path, content in files.items():
                if path.endswith(('.xhtml', '.opf')):
                    for node in ET.fromstring(content).iter():
                        href = node.get('href') or node.get('src')
                        if href and not href.startswith(('https://','http://')) and href not in files:
                            raise ValueError(f'リンク先がありません: {href}')
                archive.writestr('EPUB/' + path, content)
        with ZipFile(temp) as archive:
            if archive.testzip():
                raise ValueError('EPUBの検証に失敗しました')
        temp.chmod(output.stat().st_mode & 0o777 if output.exists() else 0o644)
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(__file__).resolve().parent.parent / 'translation' / 'minjo_isshin_modern_japanese.md'
    parser.add_argument('source', nargs='?', type=Path, default=default)
    parser.add_argument('-o', '--output', type=Path)
    args = parser.parse_args()
    output = args.output or args.source.with_suffix('.epub')
    if output.suffix.lower() != '.epub' or output.resolve() == args.source.resolve():
        parser.error('出力先には原稿と異なる EPUB ファイルを指定してください')
    build(args.source, output)
    print(output)
