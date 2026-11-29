"""Lint the 民情一新 modern-Japanese manuscript: paragraph ends, page links, brackets, glossary."""
import argparse
from pathlib import Path
import re
import sys

PDF = re.escape('https://iiif.lib.keio.ac.jp/FKZ/F7-A31/pdf/F7-A31.pdf')
PAGE_LINK = re.compile(rf'\[原本(\d+)(?:–(\d+))?頁\]\({PDF}#page=(\d+)\)')
IMAGE_LINK = re.compile(rf'\[画像第(\d+)(?:–(\d+))?コマ\]\({PDF}#page=(\d+)\)')
SENTENCE_END = tuple('。」〕）』')
PAIRS = ['〔〕', '（）', '『』']
# 用語集（docs/BOOK_GUIDE.md）と誤解されやすい訳語（docs/TRANSLATION_GUIDE.md）に反する語
FORBIDDEN = {
    '狼狽': 'うろたえる',
    '理想社会': '想像上の社会',
    '機関車': '汽車',
    '社会主義者': '社会党',
    '自由派': '自由党',
    '玄斎': '鷧斎',
    '警告を鳴らす': '警鐘を鳴らす',
    '名誉がる': '誇る',
    '気の毒で済まない': '気の毒なだけでは済まない',
}


def lint(lines):
    errors = []
    section = ''
    last_page = 0
    quote_depth = 0
    for n, line in enumerate(lines, 1):
        def error(message):
            errors.append(f'L{n}: {message}')

        if line.startswith('## '):
            if quote_depth:
                errors.append(f'L{n}: 前の節で「が閉じていない')
            section, quote_depth = line[3:], 0
            continue
        if not line or line.startswith(('#', '|')):
            continue
        if line.startswith(('[原本', '[画像')):
            page = PAGE_LINK.fullmatch(line)
            image = IMAGE_LINK.fullmatch(line)
            if page:
                start, end, target = (int(g) if g else None for g in page.groups())
                if target != start + 10:
                    error(f'リンク先 #page={target} が原本{start}頁（#page={start + 10}）と合わない')
                if end is not None and end <= start:
                    error(f'頁の範囲 {start}–{end} が逆順')
                if start < last_page:
                    error(f'頁の並びが逆行している（{last_page} → {start}）')
                last_page = max(last_page, end or start)
            elif image:
                start, end, target = (int(g) if g else None for g in image.groups())
                if target != start:
                    error(f'リンク先 #page={target} が画像第{start}コマと合わない')
            else:
                error('頁リンクの形式が違う')
            if n + 1 >= len(lines) or lines[n] != '' or not lines[n + 1] or lines[n + 1].startswith('['):
                error('リンク行の後は空行、続いて本文か表が来る')
            continue

        prose = section == '緒言' or section.startswith('第')
        if prose and not line.endswith(SENTENCE_END):
            error(f'段落が文の途中で終わっている: …{line[-15:]}')
        for open_, close in PAIRS:
            if line.count(open_) != line.count(close):
                error(f'{open_}{close} が段落内で対応していない')
        opens, closes = line.count('「'), line.count('」')
        if quote_depth and line.startswith('「'):
            opens -= 1  # 複数段落にわたる引用の続き
        quote_depth += opens - closes
        if quote_depth < 0:
            error('」が「より多い')
            quote_depth = 0
        if prose:
            for word, replacement in FORBIDDEN.items():
                if word in line:
                    error(f'「{word}」は使わない（→「{replacement}」）')
    if quote_depth:
        errors.append('末尾: 「が閉じていない')
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(__file__).resolve().parent.parent / 'translation' / 'minjo_isshin_modern_japanese.md'
    parser.add_argument('source', nargs='?', type=Path, default=default)
    args = parser.parse_args()
    problems = lint(args.source.read_text(encoding='utf-8').split('\n'))
    print('\n'.join(problems) or 'OK')
    sys.exit(1 if problems else 0)
