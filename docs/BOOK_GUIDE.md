# 『民情一新』の決まり

本書に固有の決まり。コマンドはリポジトリの最上位で実行する。一般的な指針は [TRANSLATION_GUIDE.md](TRANSLATION_GUIDE.md) にある。

## 原本

`original/minjo_isshin_original.pdf` は、原本N頁がPDFのN+10ページにあたる。

```sh
N=27  # 原本の頁
pdftoppm -f $((N+10)) -l $((N+10)) -r 100 -png original/minjo_isshin_original.pdf /tmp/page
```

各段落の前には、原本画像へのリンク行を置き、空行を挟んで本文を書く。

```
[原本N頁](https://iiif.lib.keio.ac.jp/FKZ/F7-A31/pdf/F7-A31.pdf#page=N+10)
```

- 頁の範囲は「原本N–M頁」と書く（enダッシュ）。
- リンク先は開始頁にする。

## 文字起こし

- 手で直すのは `transcription/minjo_isshin_ocr.txt` だけ。`minjo_isshin_aozora.txt` と `minjo_isshin_aozora_sjis.zip` は、`python3 scripts/build_aozora.py` で作り直す。
- `minjo_isshin_ocr.txt` は原本の行どおりに改行しているので、誤りが行をまたいでいることがある。
- `minjo_isshin_ocr.txt` では、段落の初めの行の行頭に全角空白を置き、本文中の表は前後を空行で区切る。青空文庫形式の段落と表は、これをもとに組まれる。
- Shift_JIS にない字が新しく出てくると、`build_aozora.py` がエラーで知らせる。そのときは `scripts/sjis_gaiji.tsv` に青空文庫の外字表記を足す。
- 原本の合字ドモ（𪜈）は、とくに「〜レ」の後で全編にわたって落ちている。

## 典拠

第四章のロシア近世史は、エッカルト『Modern Russia』（1870年）による。人名・地名や数字の確認に使う。
https://archive.org/details/modernrussiacom00eckagoog

## 用語集

| 原文 | 訳語 | 備考 |
|---|---|---|
| 保守／進取 | 保守／進取 | 本書の鍵語。言い換えない |
| 守舊／改進 | 守旧／改進 | |
| 狼狽 | うろたえる | 緒言で繰り返す鍵語。「びっくり」「戸惑う」は使わない |
| 想像社會 | 想像上の社会 | 「理想社会」は不可（原文にない肯定的評価が入る） |
| 蒸氣船車 | 蒸気船・汽車 | 「機関車」と混ぜない |
| 利器 | 道具（強力な道具） | |
| 社會黨／自由黨／虚無黨 | 社会党／自由党／虚無党 | 「社会主義者」「自由派」と混ぜない |
| 機轉（政権交代の） | 回り方の妙 | 「滑ナリ」と続く所では「回り方が滑らか」 |
| 近時 | 近年 | ただし「近時文明」は「近代文明（モダン・シヴィリゼーション）」 |
| 上國 | 先進国 | |
| 一新 | 一新 | 書名の語。「変化」にしない |
| 智／愚 | 知恵のある人／ない人 | |
| 士君子 | 学者や知識人 | |
| 愚民 | 愚民 | 「庶民」に和らげない |
| 世界ノ政府 | 世界の政府 | 「世界」を落とすと明治政府の話に読める |

## 仕上げ

### 機械チェック

```sh
python3 scripts/lint.py   # 問題がなければ OK と表示し、あれば行番号つきで列挙する
```

`scripts/lint.py` が調べること:

- 段落が文の途中で終わっていないか（緒言と各章のみ）
- 頁リンクの形式、リンク先が原本の頁+10になっているか、頁の並びが逆行していないか
- リンク行の後に空行と本文が続いているか
- 括弧の対応（〔〕（）『』は段落内、「」は複数段落にわたる引用も考慮）
- 用語集に反する語（例：狼狽、理想社会、機関車）。語の一覧は `scripts/lint.py` の `FORBIDDEN` にある

### EPUB

```sh
python3 scripts/build_epub.py   # translation/minjo_isshin_modern_japanese.md から同じ場所に .epub を作る
```

- 縦書きのEPUBでは、`scripts/build_epub.py` が算用数字を漢数字に変換する。
- スタイルは `scripts/book.css`。
- EPUBの表紙には、慶應義塾大学メディアセンター所蔵の原本PDF第7コマ（扉）から飾り枠を含めて切り出した `original/minjo_isshin_cover.jpg` を使う。通常のビルドにはこのJPEGだけで足りる。原本PDFから作り直すには次を実行する。

  ```sh
  pdfimages -f 7 -l 7 -j original/minjo_isshin_original.pdf /tmp/minjo-page7
  convert /tmp/minjo-page7-000.jpg -crop 1264x1808+44+186 +repage -quality 94 original/minjo_isshin_cover.jpg
  ```

- `scripts/build_epub.py` は次の文字列を完全一致で扱う。変えるときはスクリプトも直す。
  - 署名「明治十二年七月七日、著者記す。」
  - 結び「『民情一新』終わり。」
  - 頁リンク行の形式
  - 表の見出し「首相」「老中勝手方」
