# 『民情一新』の文字起こし

慶應義塾大学所蔵の著者蔵版を対象に、原本PDFから翻刻の初稿を作ります。公開中の校訂本文は [minjo_isshin_ocr.txt](../../transcription/minjo_isshin_ocr.txt) です。初稿の作成後に行った人手による校正は、この処理の対象外です。

## 実行

[原本PDFの取得手順](../../README.md#原本) に従ってPDFを保存し、以下はこのリポジトリのルートで実行します。画像化には Poppler の `pdftoppm`、文字認識には Python 3.11 以上と国立国会図書館の [NDLOCR-Lite](https://github.com/ndl-lab/ndlocr-lite) を使います。以下は Linux・macOS で `uv` を使う例です。エンジンと学習済みモデルは上流リポジトリから取得します。

```sh
git clone https://github.com/ndl-lab/ndlocr-lite ../ndlocr-lite
git -C ../ndlocr-lite checkout ba8bb854d7b3f8e904bebc47e710a9ce64ade939
uv sync --locked --group ocr --python 3.11

uv run --locked --group ocr --python 3.11 scripts/ocr/recognize.py \
  original/minjo_isshin_original.pdf ../ndlocr-lite/src/ocr.py .ocr-work

uv run --locked scripts/ocr/transcribe.py .ocr-work --raw
uv run --locked scripts/ocr/transcribe.py .ocr-work
```

| ファイル | 内容 |
|---|---|
| [transcription/minjo_isshin_ocr_raw.txt](../../transcription/minjo_isshin_ocr_raw.txt) | 手を加える前のOCR。再生成先は `.ocr-work/minjo_isshin_ocr_raw.txt`。各コマに照合用の見出しを加え、欄外の文字・誤認識・空行も認識順に収録。本文160頁には作業時の出力を用い、扉・目録・奥付・書目の6コマは公開用に同じ原本から追加認識。 |
| `.ocr-work/ocr-draft.txt` | 本文枠の抽出と作業時の補正を適用した下書き。 |
| [transcription/minjo_isshin_ocr.txt](../../transcription/minjo_isshin_ocr.txt) | その後の校正を反映した翻刻。手で直すのはこのファイル。 |

PDF第7、9–171、173–174コマ（扉・目録・本文160頁・奥付・書目）を長辺1800ピクセルのJPEGにし、8コマずつ処理します。作業ディレクトリの `json/page-NNN.json` には認識文字と座標が残ります。同じコマンドを再実行すると、完了済みのコマを飛ばします。モデルや画像化条件を変えて試す際は別の作業ディレクトリを指定してください。

## 照合と補正

```sh
uv run --locked scripts/ocr/transcribe.py .ocr-work --inspect
cmp .ocr-work/minjo_isshin_ocr_raw.txt transcription/minjo_isshin_ocr_raw.txt
diff -u .ocr-work/ocr-draft.txt transcription/minjo_isshin_ocr.txt
```

`--inspect` は、本文枠にある縦の列数・認識行数が通常の10と異なるコマ、または空の認識行があるコマを表示します。割注や表でも列数は変わるため、原本画像と照らし合わせる目安として使います。

[corrections.json](corrections.json) のキーはPDFのコマ番号です。`pages` は扉・目録・表などをコマ単位で転記した行、`edits` は本文枠の認識行に加えた補正です。`offset` は先頭を0とする行位置で、`before` の行が一致するときだけ `after` に置き換えます。認識結果が異なるときは該当コマを表示して停止します。

作業時のエンジンは NDLOCR-Lite 2.0.0（上記コミット、CPU使用）で、検出器の ONNX Runtime のスレッド数を4に設定していました。当時の下書きの SHA-256（UTF-8、LF）は `896e0b9cf6bea943a24e01c7503619d9336462307da4f152b96d9f4170dbaaac` です。
