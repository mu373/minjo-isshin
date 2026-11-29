# 民情一新 現代語訳

福澤諭吉『民情一新』（明治12年／1879年）の文字起こしと現代語訳。

## 本書の概要

> 「文明論之概略」と共に福沢の歴史観を知る上において見遁がすことのできない重要な著作である。「文明論之概略」において、福沢は歴史を動かすものは一二の英雄豪傑の力ではなくて時勢であると論じた。この「民情一新」においては更にその論緒を発展させて、時勢を動かすものは交通の便によると説いた。十九世紀文明の急速なる発達は蒸汽船車、電信、郵便、印刷の発明工夫に基ずくもので、結局蒸汽力を人類が利用することを知ったのが、近時文明の進歩の最も大きな原因で、しかもこの蒸汽力利用の発明によって、これを発明した人類自身が急激なる変化に遭遇して周章狼狽しているのが、現在の世態民情であると福沢はいった。＜略＞

出典：[慶應義塾大学メディアセンターデジタルコレクション『民情一新』](https://dcollections.lib.keio.ac.jp/ja/fukuzawa/a31/95)

## 構成

| ディレクトリ | 内容 |
|---|---|
| `original/` | 原本PDF、IIIFマニフェスト |
| `transcription/` | 文字起こし。`minjo_isshin_ocr_raw.txt`（未校正のOCR出力、手動編集しない）、`minjo_isshin_ocr.txt`（原本の行どおり。これを手で直す）と、そこから生成する `minjo_isshin_aozora.txt`（青空文庫形式）、`minjo_isshin_aozora_sjis.zip`（同 Shift_JIS） |
| `translation/` | 現代語訳 `minjo_isshin_modern_japanese.md` とEPUB |
| `docs/` | 翻訳ガイド |
| `scripts/` | 青空文庫形式とShift_JIS版の生成（`build_aozora.py`, `sjis_gaiji.tsv`）、EPUB生成（`build_epub.py`, `book.css`）、原稿チェック（`lint.py`） |

## 原本

底本は慶應義塾大学所蔵の著者蔵版（明治12年8月刊、請求記号 福 31-5 著作）。

- 書誌情報: https://dcollections.lib.keio.ac.jp/ja/fukuzawa/a31/95
- 原本PDF: https://iiif.lib.keio.ac.jp/FKZ/F7-A31/pdf/F7-A31.pdf
- IIIFマニフェスト: https://dcollections.lib.keio.ac.jp/sites/default/files/iiif/FKZ/F7-A31/manifest.json

原本PDFは次のコマンドで取得できる。原本N頁は、PDFのN+10ページにあたる。

```sh
curl -o original/minjo_isshin_original.pdf https://iiif.lib.keio.ac.jp/FKZ/F7-A31/pdf/F7-A31.pdf
```

## 生成とチェック

原本PDFから翻刻の初稿を再作成する手順は [OCRと補正](scripts/ocr/README.md) を参照してください。

以下の生成・チェックはリポジトリのルートで実行します。これらのスクリプトはPythonの標準ライブラリだけを使います。

```sh
uv run scripts/build_aozora.py  # 文字起こしから青空文庫形式とShift_JIS版を作る
uv run scripts/lint.py          # 現代語訳の機械チェック
uv run scripts/build_epub.py    # 現代語訳からEPUBを作る
```

## 翻訳の指針

- 一般的な指針: [docs/TRANSLATION_GUIDE.md](docs/TRANSLATION_GUIDE.md)
- 本書固有の決まり（用語集、頁リンク、仕上げのチェック）: [docs/BOOK_GUIDE.md](docs/BOOK_GUIDE.md)

## ライセンス

- **文書: [CC0 1.0](LICENSE-CC0)**。現代語訳、訳注、文字起こしの校訂・編集部分、README（引用部分を除く）、`docs/` のガイドに適用。EPUBや青空文庫形式で配布する文章についても同様。
- **ツール: [MIT](LICENSE-MIT)**。`scripts/` のPythonスクリプト、スタイルシート、外字変換表に適用。

`original/` の表紙画像、IIIFマニフェストは慶應義塾大学の提供資料に由来し、本プロジェクトのライセンスの対象外です。表紙画像は[『民情一新』](https://dcollections.lib.keio.ac.jp/ja/fukuzawa/a31/95)（慶應義塾大学メディアセンターデジタルコレクション）第7コマの扉を切り出したものです。[画像データの利用条件](https://www.lib.keio.ac.jp/mita/files/Terms_of_Service.pdf)
