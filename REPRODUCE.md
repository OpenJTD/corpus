# Reproducing the initial trial

The manifest gives the literal-byte recipe for each synthetic input. Both are
logical stream fragments, not CFB containers or native JTD files. Byte spans are
zero-based and half-open. All their content is self-authored synthetic text.

Run `python3 tools/verify.py` from this repository to check the bytes against
their hashes, sizes, and expected text spans. This uses the Python standard
library and does not verify an engine.

For rjtd, feed each `.bin` file directly to
`rjtd_core::document_text::extract_document_text` and
`rjtd_core::document_text::map_document_text`. Compare plain text and each
entry's kind, `byte_start`, `byte_end`, and text to `expected/*.json`.
The full-document CLI expects a CFB document and is not the adapter for these
logical streams. The corresponding existing rjtd tests are:

```sh
cd rjtd
cargo test -p rjtd-core --locked extracts_utf16be_runs_after_text_marker
cargo test -p rjtd-core --locked excludes_style_tail_text_markers_after_the_declared_content
```

The first test uses different self-authored text but exercises the same marker
path; the second matches the style-tail bytes. Record engine/version and
executed/skipped cases for every comparison. Tika JTD+ results remain pending;
do not count a missing adapter as successful differential testing.

<!-- native-documents: begin -->
# Native documents: ruby on/off (rb15-fit-plain, rb15-half, rb15-over)

These three are complete JTD files saved by Ichitaro 2026, not stream
fragments. The experiment changes one variable: `rb15-fit-plain` has no
ruby; `rb15-half` and `rb15-over` add one ruby annotation (a reading of 5
and of 7 characters) to the same two characters of the same 81-character
body. The files differ in other streams too, as every save does (summary
streams, `/RelatedDocuments`, layout records). Each manifest item names
the generator, its version and commit, the Sample Catalog with its SHA-256,
and the catalog sample the generator executed.

Each native item also has a `reference_pdf`: Ichitaro's own PDF of the
document, saved as PDF from the saved JTD by the generator. `verify.py`
checks only its PDF header, path, size and hash, and no layout value of the
PDF is asserted in the expected files. The PDFs embed a glyph subset of
YuMincho-Regular (Version 1.92, a Microsoft supplied font, © 2019 JIYUKOBO
Ltd.) under its editable embedding permission (fsType 0x0008); that subset
stays under its provider's terms, Apache-2.0 does not extend to it, and no
complete or installable font is distributed. The PDFs' document information
holds `/Author` `user`, `/Producer` 一太郎 (the product name) and timestamps.

`tools/verify.py` reads `/DocumentText` from each file with a minimal
compound-file reader (standard library only), checks its hash against
`surface_sha256`, and checks every expected span against those stream bytes.
The kinds are rjtd's names: `text` (a run after a `0x001F` marker),
`control` (a control code; `raw` is its bytes), `inline` and
`skipped-inline` (a `0x001D ... 0x001E` segment that rjtd's plain text keeps
or drops; the span includes both delimiters and `text` is the bytes between
them). `selector`, `raw`, `surface_stream` and `surface_sha256` are added to
the observation format for these files.

To compare an engine, read `/DocumentText` from the JTD (for rjtd:
`rjtd dump-stream <file> /DocumentText`, `rjtd text-map <file>`,
`rjtd text-tokens <file>`) and compare kind, `byte_start`, `byte_end`,
selector and text with `expected/<id>.json`. The expected files were produced
by rjtd at the commit in `producer.version`; they record rjtd's behaviour,
not an independent agreement.

Regeneration: the generator is [openjtd-specimens](https://github.com/SH1R4S4G1/openjtd-specimens)
(Apache-2.0). `samples/native/rb15.catalog.json` holds these three samples
with the same `id`, `feature`, `expected` and `document` as the 18-sample
catalog whose id and SHA-256 the manifest items record (the other 15 samples
are not published; `title` and `purpose` are rewritten, so the file's SHA-256,
recorded as `catalog_file_sha256`, differs from the recorded catalog's).
It validates against releases 0.22.1 and 0.22.4 (tags `v0.22.1`, `v0.22.4`): from the generator's
checkout, `node bin/ichitaro.mjs validate <path to rb15.catalog.json>`
(Node.js 22 or later; checked on macOS; no Ichitaro needed). `verify.py`
checks that each manifest item's `recipe.document` is the published sample. Making the documents needs Windows and a licensed Ichitaro
2026: `node bin/ichitaro-request.mjs <path to rb15.catalog.json>
<new-dir> runs --pdf` validates the Catalog, compiles each sample to an
Ichitaro macro and runs it (it opens a new document, writes the body, applies
the ruby operation, saves, reads the settings back and saves the PDF); the
generator's README describes the steps and the per-sample records. These
three files were made by a pre-release build (0.15.1) that is not in the
public repository. This set is offered as `observed`, not `reproduced`: a
rerun by the contributor would not be an independent reproduction, and no
rerun with the public release has been made, so whether the public release writes the
same `/DocumentText` as the pre-release build is not shown here. A
regenerated JTD would not be byte-identical in any case: the summary streams
hold the save time and the generator's working path; compare `/DocumentText`
(and other streams) rather than the files. In one earlier run with the same body and ruby
operation but explicit document settings, `/DocumentText` was byte-identical
to these files'; that run is not included.

What these files show and do not show:

The annotation is Ichitaro's ruby (UI term: ふりがな), set by the generator
with its defaults (no size, alignment, position or distance given).

- Observed (two documents, readings of 5 and 7 characters): the two body
  characters at bytes 106..110 of the control's `/DocumentText` are wrapped.
  Before them the annotated files insert
  `001C 0000 000C 0000 0005 0000 0205 0200 000C 0000 0000 001F 001C 0001 0007 0000 0000 0003 001D`;
  after them
  `001E 0005 0000 0001 001F 001C 0001 0007 0000 0001 0082 001D <the requested reading> 001E 0005 0000 0001 001F`.
  The two segments match the selector-3 and `0x0082` patterns of the
  [current RFC 0003, "Inline Segment Observation"](https://github.com/OpenJTD/spec/blob/050a24a8d96f18c8cff17928c28704ea8fcb3284/rfc/0003-document-text.md#inline-segment-observation)
  and of "Inline regions" in the RFC 0002 proposed in
  [OpenJTD/spec#2](https://github.com/OpenJTD/spec/pull/2) (at
  `b999db7c86b2b4ec2fcbf083f0699635bcfafe05`). `verify.py` checks the
  `0x001C` codes and the two inline spans, not the other bytes quoted here.
  The meaning of the first record, of the words after each segment and of
  the selector values is not decoded by these files.
- Observed (same two documents), header words in the terms of the proposed
  RFC 0002: header word 9 (bytes 18..20, counting 16-bit words from 0; the
  word before `TextV.01`) is `0001` in the control and `0002` in both
  annotated files; the BE-u32 content length at byte 28 is 81 in the
  control and 122 and 124 in the annotated files, which is 81 plus the
  number of code units inserted (41 and 43). Within the declared content,
  each annotated body is the control's body with exactly the two insertions
  above. No meaning of header word 9 is claimed. Other bytes of
  `/DocumentText` (for example at byte 198 of the control, after the body)
  and other streams change too.
- Not shown: other ruby positions or placements (other selectors), ruby
  formatting, or any layout value of the PDFs (included only as references).
<!-- native-documents: end -->

<!-- long-text-and-line-end: begin -->
# Native documents: long texts and line ends (lb1, lb1b, lb2, pb1, le1, kl1)

| Issue | Documents |
| --- | --- |
| [rjtd#31](https://github.com/OpenJTD/rjtd/issues/31): a part ends inside a ruby annotation | `lb1b-ruby` and `pb1-*` (excluding the controls `pb1-ruby-ends` and `pb1-ruby-starts`, where a part ends right after or right before the annotation); control without ruby: `lb1b-plain` |
| [rjtd#32](https://github.com/OpenJTD/rjtd/issues/32): a part ends inside a surrogate pair | `lb2-pair-a`; control `lb2-pair-b` |
| [rjtd#34](https://github.com/OpenJTD/rjtd/issues/34): line and page breaks | `lb1-*`, `lb1b-*`, `lb2-*`, `pb1-*`, `le1-*` |
| [rjtd#35](https://github.com/OpenJTD/rjtd/issues/35): ruby at the end of a line | `le1-ruby*` |
| [rjtd#41](https://github.com/OpenJTD/rjtd/issues/41): punctuation at the start or the end of a line | `kl1-*`, `le1-period`, `le1-bracket`, `le1-ruby*-period`, `le1-page-period` |

The PDFs embed subsets of the same font as those of the `rb15` documents above
(YuMincho-Regular, Version 1.92), under the same terms. Their document information
has the same fields and values apart from the timestamps, except that `/Author` is
`(未設定)` ("not set") in the PDFs of the two documents made by hand (`lb2-pair-a`
and `lb2-pair-b`).

## Long texts (`samples/native/long-text/`)

`lb1-n32767` has its text in one piece after `TextV.01`. In the other 15, the
stream holds an index (`QLSTV.01`, the block with ID 0) and the text in two or
three parts; rjtd describes this form in its
[research record 0003](https://github.com/OpenJTD/rjtd/blob/9274a2510a181bd03ca508037185da7e49258e66/rjtd/docs/research/0003-document-text.md#visible-inline-ranges-and-explicit-page-boundaries).
Lengths are in UTF-16 units.

| Documents | Text | Parts | Pages in Ichitaro's PDF |
| --- | --- | --- | --- |
| `lb1-n32767` | 32,767 units | no index | 26 |
| `lb1-n32768` | 32,768 units | 16,384 + 16,384 | 26 |
| `lb1-n60000` | 60,000 units | 3 × 20,000 | 47 |
| `lb1b-plain` | 40,000 units | 2 × 20,000 | 32 |
| `lb2-mark-a`, `lb2-mark-b` | as `lb1b-plain`, with eight `■` near the middle | 2 × 20,000 | 32 |
| `lb2-pair-a`, `lb2-pair-b` | as `lb2-mark-*`, with four `𠮷` (U+20BB7) for the eight `■` | 2 × 20,000 | 32 |
| `lb1b-ruby`, `pb1-*` | as `lb1b-plain`, with three ruby annotations | 20,064 + 20,065 | 32 |

In `lb2-pair-a`, part 1 ends between the two units of the third `𠮷`; in
`lb2-pair-b`, it ends between the second and the third `𠮷`. Both PDFs draw `𠮷`
four times, but the PDF text layer maps it to `□` (U+25A1). Allow for this when
you compare extracted text.

The ruby annotations have six base characters and a reading of seven. In
`/DocumentText` each takes 49 units: a record of 12, a record of 7, the base,
5 more units, a record of 7, the reading, and 5 more units. The six units of the
base are part of the original 40,000, so each annotation adds 43 units, and the
two parts together have 40,000 + 3 × 43 = 40,129 units. Only the place of the
second annotation differs between `lb1b-ruby` and the `pb1-*` documents:

| Document | Where part 1 ends |
| --- | --- |
| `pb1-ruby-ends` | right after the second annotation |
| `pb1-in-reading` | after 3 of the 7 characters of its reading |
| `pb1-between` | after 3 of the 7 units of the record before the reading |
| `pb1-in-base`, `lb1b-ruby` | after 3 of the 6 characters of its base |
| `pb1-before-base` | right before its base |
| `pb1-in-record` | after 10 of the 12 units of its first record |
| `pb1-ruby-starts` | right before the second annotation |

`lb1b-ruby` and `pb1-in-base` have the same text and settings, and were made with
different builds of the generator.

## Line ends (`samples/native/line-end/`)

### Paragraphs of 80 characters (`le1-*`)

Every paragraph has 80 characters. The first one has `漢字` at characters 10–11,
35–36 and 40–41 in all 11 documents, and at most one of these has a ruby
annotation (`かんじ`). The nine documents in the table have three paragraphs. The
last column gives the number of characters in each line of Ichitaro's PDF, with
`/` between the paragraphs. Ichitaro prints a page number at the foot of every
page, such as `-1-`; the numbers of lines in this section leave it out.

| Document | Ruby on characters | Second paragraph | Lines in Ichitaro's PDF |
| --- | --- | --- | --- |
| `le1-fit` | none | no punctuation at the line end | 40 40 / 40 40 / 40 40 |
| `le1-period` | none | character 41 is `。` | 40 40 / 39 40 1 / 40 40 |
| `le1-bracket` | none | character 40 is `「` | 40 40 / 39 40 1 / 40 40 |
| `le1-ruby10-fit` | 10–11 | as `le1-fit` | 40 40 / 40 40 / 40 40 |
| `le1-ruby35-fit` | 35–36 | as `le1-fit` | 40 40 / 40 40 / 40 40 |
| `le1-ruby40-fit` | 40–41 | as `le1-fit` | 39 40 1 / 40 40 / 40 40 |
| `le1-ruby10-period` | 10–11 | as `le1-period` | 40 40 / 39 40 1 / 40 40 |
| `le1-ruby35-period` | 35–36 | as `le1-period` | 40 40 / 39 40 1 / 40 40 |
| `le1-ruby40-period` | 40–41 | as `le1-period` | 39 40 1 / 39 40 1 / 40 40 |

`le1-page-fit` and `le1-page-period` have 24 paragraphs and two pages. Their
second paragraphs are those of `le1-fit` and `le1-period`, and are broken in the
same way; all other paragraphs are 40 40. So `le1-page-fit` has 48 lines (40 and
8 on the two pages) and `le1-page-period` has 49 (40 and 9).

### Punctuation at the 40-character boundary (`kl1-*`)

Each document has one paragraph of `あ` and `い`, and all but `kl1-plain` have
punctuation. The first six are the examples of rjtd#41, with the settings of a new
document. The last column gives the number of characters in the first line, and
then the text of the second line.

| Document | Text | Lines in Ichitaro's PDF |
| --- | --- | --- |
| `kl1-plain` | 40 × `あ` + `い` (plain text, for comparison) | 40 / `い` |
| `kl1-period` | 40 × `あ` + `。い` | 39 / `あ。い` |
| `kl1-comma` | 40 × `あ` + `、い` | 39 / `あ、い` |
| `kl1-close` | 40 × `あ` + `」い` | 39 / `あ」い` |
| `kl1-open` | 39 × `あ` + `「い」` | 39 / `「い」` |
| `kl1-paren` | 39 × `あ` + `（い）` | 39 / `（い）` |

The other four have the text 20 × `あ` + `、` + 19 × `あ` + `。い`, and differ only in
the settings of Ichitaro's typesetting (体裁) for the document. The Catalog gives
their page settings; the values are those of a new document (40 characters × 40
lines, margins of 30 mm).

| Document | Settings changed | Lines in Ichitaro's PDF |
| --- | --- | --- |
| `kl1-inner` | none | 41 / `い` |
| `kl1-inner-no-push-in` | 追い込み off | 39 / `あ。い` |
| `kl1-inner-hanging` | 追い込み off, ぶら下げ on | 41 / `い` |
| `kl1-inner-no-kinsoku` | 禁則処理 off | 40 / `。い` |

禁則処理 is the handling of characters that must not start or end a line, 追い込み
("push in") pulls a character into the line, and ぶら下げ ("hanging") lets
punctuation stand outside the right margin. In a new document, the first two are on
and the third is off. Turning 禁則処理 off also turns off 追い込み and the handling of
adjacent brackets (括弧類の重なり処理). In the first line of `kl1-inner`, `、` and `。` take half the
usual width; in that of `kl1-inner-hanging`, `。` is outside the right margin.

## Expected files

The expected files hold bytes of `/DocumentText`. A script of the contributor,
which is not published, read them from the files. In the 15 documents with an
index, it finds the parts with the block list at the end of the stream and the
lengths in the index. In the other 22 (`lb1-n32767` and the 21 short documents),
the text is one piece after `TextV.01`, which is followed by its length. The
script finds the ruby annotations by their records.

- `index`: the block with ID 0.
- `part-start`, `part-end`: the first and the last 16 units of each part.
- `inline`, `skipped-inline`: the base and the reading of each ruby annotation,
  named as in the `rb15` files. When a part ends inside one, its two pieces are
  `inline-piece` or `skipped-inline-piece`.
- `text`: the text outside the ruby annotations, in the short documents only. In a
  document without ruby, this is the whole text.

`body` is not checked by `verify.py`. It gives the length and the SHA-256 of the
whole text in UTF-16BE (all parts joined, with the bases and without the ruby
records and readings), the readings, and the length of each part. This text
matches the Sample Catalog (for `lb2-pair-*`, that of `lb2-mark-*` with the
replacement).

The numbers of pages and lines above are read from the PDFs. They are not in the
expected files.

`manifest.json` does not repeat the text of the 14 generated long documents: their
`recipe` has a `catalog_file`, like that of the short ones, but no `document`.
For these 14, `verify.py` checks the Catalog and that it contains the sample, but
it cannot detect a `sample_id` that points to another sample of the same Catalog.
The text and the places of the ruby annotations in each of them were therefore
compared with its sample separately, and they are the same.
The Catalog that was run for `lb1-*` has five samples. `lb1.catalog.json` holds only
the three that are published here, so its SHA-256 differs from the one in
`provenance.method`. The other five Catalogs are the files that were run.

## Not shown

These documents do not cover:

- fonts, font sizes, paper sizes and line-breaking settings other than those above
- vertical text
- half-width and Latin text
- two or more punctuation marks in a row at the end of a line
- a ruby base that is longer than a line
- a part that ends inside a table, a note or a header
- summary version strings other than `2026-8/Pro/Government`, which all 37 have

Also note:

- Only one document (`lb2-pair-a`) has a part that ends inside a surrogate pair.
- The tables give lines and pages, not the positions of the characters.
- These files do not decode the meaning of the ruby records.

## Regenerating the documents

`lb1-*`, `lb1b-*` and `lb2-mark-*` were made by a development build of the
generator numbered 0.58.0, and `pb1-*`, `le1-*` and `kl1-*` by one numbered 0.62.0. Neither
build is in the public repository. The public release, which is also numbered
0.62.0, compiles all 35 samples to the same Recipes (same SHA-256), but they have
not been regenerated with it. The two documents with the same text and settings,
`lb1b-ruby` (0.58.0) and `pb1-in-base` (0.62.0), were made two weeks apart, and
their `/DocumentText` is the same byte for byte.

Regenerating them needs Windows, Ichitaro 2026 and Node.js 22 or later, and Ichitaro
must be closed. In a checkout of
[openjtd-specimens at v0.62.0](https://github.com/SH1R4S4G1/openjtd-specimens/tree/v0.62.0),
for example for `le1`:

```powershell
mkdir tmp, output
node bin/ichitaro-request.mjs <path>/le1.catalog.json tmp/le1 runs --pdf
node bin/ichitaro-package.mjs tmp/le1 output/le1
```

Each sample is then in `output/le1/samples/<sample>/` as `document.jtd` and
`document.pdf`. The files will not be the same byte for byte, because the summary
streams hold the save time and a working path; compare `/DocumentText`. The steps for
`lb2-pair-a` and `lb2-pair-b` are in `samples/native/long-text/hand-made.md`.
<!-- long-text-and-line-end: end -->

<!-- line-breaking-settings: begin -->
# Native documents: line-breaking settings (ks1, ks2, ks3m, ks3mr)

These 25 documents are in `samples/native/line-breaking-settings/`. They belong to
[rjtd#41](https://github.com/OpenJTD/rjtd/issues/41) and to the section
"Japanese line-breaking settings" of
[RFC 0002 in spec#3](https://github.com/OpenJTD/spec/blob/bf114518c89eea691a7cc5d9a36df7c6da41d67c/rfc/0002-document-text.md#japanese-line-breaking-settings),
which describes how to read the stored values.

The settings are those of 文書スタイル → 体裁 → 和文体裁 in Ichitaro. Two of them are lists
of characters: 行頭禁則文字 (not allowed at the start of a line) and 行末禁則文字 (not
allowed at the end of a line). A new document uses the lists that are built into
Ichitaro 2026. They have 29 and 16 characters.

The PDFs embed subsets of the same font as those of the `rb15` documents above
(YuMincho-Regular, Version 1.92), under the same terms.

## Generated documents (`ks1-*`, `ks2-*`)

Each document has one paragraph. The Catalogs give the page settings of a new
document (40 characters × 40 lines, margins of 30 mm) and the changed settings.

In the first two tables, the text is that of `kl1-inner` (in
`samples/native/line-end/`): 20 × `あ` + `、` + 19 × `あ` + `。い`. `kl1-inner` has the
same page settings and no changed setting, so it is the control. Its first line has
41 characters, and its second line is `い`. The last column of the tables gives the
number of characters in the first line of Ichitaro's PDF, and then the text of the
second line.

### Options

| Document | Settings changed | Lines in Ichitaro's PDF |
| --- | --- | --- |
| `ks1-push-bracket-off` | 追い込み off, 括弧類の重なり処理 off | 39 / `あ。い` |
| `ks1-hang-bracket-off` | 追い込み off, ぶら下げ on, 括弧類の重なり処理 off | 41 / `い` |
| `ks1-justify-off` | ジャスティフィケーション off | 41 / `い` |
| `ks1-justify-kinsoku-off` | ジャスティフィケーション off, 禁則処理 off | 40 / `。い` |
| `ks1-western-space-off` | 和欧文間スペース off | 41 / `い` |
| `ks1-western-tight-off` | 欧文密着 off | 41 / `い` |
| `ks1-ja-alnum-off` | 和文フォント半角英数字 off | 41 / `い` |

The section on `kl1-*` above explains 追い込み, ぶら下げ, 禁則処理 and
括弧類の重なり処理, and what else 禁則処理 turns off. ジャスティフィケーション is
justification. 和欧文間スペース is the space between Japanese and Western text,
欧文密着 is close-set Western text, and 和文フォント半角英数字 uses the Japanese font for
half-width letters and digits.

### Lists

| Document | List | Change from the built-in list | List length | Lines in Ichitaro's PDF |
| --- | --- | --- | ---: | --- |
| `ks1-start-swap-one` | 行頭禁則文字 | `！` replaced with `ー` | 29 | 41 / `い` |
| `ks1-start-drop-last` | 行頭禁則文字 | `〵` removed | 28 | 41 / `い` |
| `ks1-start-add-two` | 行頭禁則文字 | `ーぁ` added at the end | 31 | 41 / `い` |
| `ks1-start-long` | 行頭禁則文字 | `ぁぃぅぇぉっゃゅょゎー` added at the end | 40 | 41 / `い` |
| `ks2-start-7` | 行頭禁則文字 | only the first 7 characters | 7 | 41 / `い` |
| `ks2-start-23` | 行頭禁則文字 | only the first 23 characters | 23 | 41 / `い` |
| `ks1-end-swap` | 行末禁則文字 | `｛` replaced with `＜` | 16 | 41 / `い` |
| `ks1-end-drop-first` | 行末禁則文字 | `（` removed | 15 | 41 / `い` |
| `ks1-end-add` | 行末禁則文字 | `＜` added at the end | 17 | 41 / `い` |
| `ks2-end-7` | 行末禁則文字 | only the first 7 characters | 7 | 41 / `い` |
| `ks1-short` | 行頭禁則文字 | only the first 2 characters | 2 | 41 / `い` |
| | 行末禁則文字 | only the first 1 character | 1 | |
| `ks1-mixed` (also 追い込み off) | 行頭禁則文字 | `ﾟ` removed, `々` added at the end | 29 | 39 / `あ。い` |
| | 行末禁則文字 | `〴` removed | 15 | |

### Lists that change the line break

These three documents have other texts. Each one has the same text as its control,
which is in `samples/native/line-end/`. The Catalog entries of these three controls
do not give the page settings, so they are those of a new document. The values are the
same as in `ks2-*`, but section `0x1006` of `/DocumentViewStyles` is stored differently.

| Document | Text | Change from the built-in list | Lines in Ichitaro's PDF | Control |
| --- | --- | --- | --- | --- |
| `ks2-no-period` | 40 × `あ` + `。い` | `。` removed from 行頭禁則文字 | 40 / `。い` | `kl1-period`: 39 / `あ。い` |
| `ks2-add-i` | 40 × `あ` + `い` | `い` added at the end of 行頭禁則文字 | 39 / `あい` | `kl1-plain`: 40 / `い` |
| `ks2-no-open` | 39 × `あ` + `「い」` | `「` removed from 行末禁則文字 | 40 / `い」` | `kl1-open`: 39 / `「い」` |

## Documents made by hand (`ks3m-base`, `ks3mr-*`)

These show the lists before a change, after it, and after changing them back in the
dialog. The text is `あいう`. The steps are in
`samples/native/line-breaking-settings/hand-made.md`.

| Document | Made from | Change |
| --- | --- | --- |
| `ks3m-base` | a new document | none |
| `ks3mr-changed` | `ks3m-base` | `。` removed from 行頭禁則文字, `い` added at the end of 行末禁則文字 |
| `ks3mr-restored` | `ks3mr-changed` | both lists changed back |

The stored bytes of the two lists in `ks3mr-restored` are the same as in `ks3m-base`.

## Expected files

The expected files hold the bytes of three sections of `/DocumentViewStyles`: `0x1007`
(options), `0x1008` (行頭禁則文字) and `0x1009` (行末禁則文字). They do not say what the
values mean.

- `section_start` and `section_end` give the place of the section, with its header of
  four bytes (code and payload length, both BE-u16).
- `payload` holds the bytes after the header.
- `raw` holds the bytes from `byte_start` to `byte_end`. `verify.py` compares these with
  the file. It accepts only even offsets, so `raw` includes one more byte before a
  section that starts at an odd offset, and one more after a section that ends at one.

`verify.py` does not check `payload`, `section_start` and `section_end`. They were
compared with `raw` separately.

For comparison, `kl1-inner` has these payloads: `84 07 00 00 80 07 05 01 01 00`
(`0x1007`), `00 00 00 20 00 00` (`0x1008`) and `00 00 01 00 00` (`0x1009`). The two lists
have the same payloads in `ks3m-base`. Its `0x1007` has one more value (`0b`: group 2,
bit 2), but the four options that the RFC describes read the same.

The numbers of characters in each line are read from the PDFs. They are not in the
expected files.

## Not shown

These documents do not cover:

- settings of page styles and frames, and documents with several sheets
- vertical text, and Western text: the options for Western text are changed, but the
  documents contain none
- how ジャスティフィケーション is stored: turning it off changes none of these three
  sections. In `ks1-justify-off`, section `0x100b` differs from that of `kl1-inner`,
  but it is not decoded
- an Ichitaro whose own default settings were changed
- summary version strings other than `2026-8/Pro/Government`, which all 25 have

## Regenerating the documents

`ks1-*` and `ks2-*` were made by the same development build of the generator as `kl1-*`.
The public release 0.62.0 compiles all 22 samples to the same Recipes, but they have
not been regenerated with it. The commands in the section on `lb1` to `kl1` above work
for `ks1.catalog.json` and `ks2.catalog.json` too; compare the three sections of
`/DocumentViewStyles`.
<!-- line-breaking-settings: end -->

<!-- paragraph-rows: begin -->
# Native documents: rows of paragraphs (br1, pn9b, tr1m)

These six documents are in `samples/native/paragraph-rows/`. `br1-*` and `pn9b-m30-s1000`
are the examples in [rjtd#46](https://github.com/OpenJTD/rjtd/issues/46). `tr1m-*` were
made for [rjtd#48](https://github.com/OpenJTD/rjtd/pull/48). In Ichitaro's PDFs of these
documents, no empty row is added after a paragraph, and a blank paragraph takes one row.

The PDFs embed subsets of the same font as those of the `rb15` documents above
(YuMincho-Regular, Version 1.92), under the same terms.

## Blank paragraphs (`br1-plain`, `br1-control`)

Both documents have the same text: four lines, `段落一の本文です。` to
`段落四の本文です。`, and then a small ruled table with paragraphs of full-width spaces
around it. There is no blank paragraph between the first two lines, one between the second
and the third, and two between the third and the fourth. The page has 40 characters × 40
lines and margins of 30 mm (top and bottom), 20 mm (left) and 40 mm (right).

The only setting that differs is the spacing before a paragraph. In `br1-control`, the
third and the fourth line have 1 mm (2.8 pt) of spacing before them. In the body of
`/DocumentText`, a record (`0x001c` … `0x001f`) then stands between the blank paragraphs
and the next line of text. In `br1-plain`, the four lines and the blank paragraphs are
one stretch of text without a record. The files differ in other streams too: the summary
streams, `/RelatedDocuments`, the styles and the layout records.

The table shows the distance from one line to the next in Ichitaro's PDF, in points.
One row is about 16.8 pt.

| Document | No blank paragraph | One blank paragraph | Two blank paragraphs |
| --- | ---: | ---: | ---: |
| `br1-plain` | 16.8 | 33.6 | 50.3 |
| `br1-control` | 16.8 | 36.5 | 53.2 |
| Rows, in both documents | 1 | 2 | 3 |

In `br1-control`, the second and the third distance include the 2.8 pt of spacing
before the line.

## Many paragraphs (`pn9b-m30-s1000`)

This document has 136 paragraphs, and none of them is blank. The page settings are those
of a new document (40 characters × 40 lines, margins of 30 mm). In Ichitaro's PDF, the
text has 150 lines on four pages: 40, 40, 40 and 30. So no row is added after a
paragraph.

The document comes from a study of page numbers, so its page numbers start at 1000. The
Catalog of that study has 51 samples; `pn9b.catalog.json` holds only this one.

## Blank paragraphs next to tables (`tr1m-*`)

These three documents were made by hand, with the steps in
`samples/native/paragraph-rows/hand-made.md`. `tr1m-base` has five paragraphs,
`段落一です。` to `段落五です。`, and five small ruled tables between them. There are no, one or
two blank paragraphs above and below the tables, and one between the third and the fourth
table. The page settings are those of a new document (40 characters × 40 lines, margins of
30 mm). The other two documents each have one edit:

| Document | Made from | Edit |
| --- | --- | --- |
| `tr1m-base` | a new document | none |
| `tr1m-less` | `tr1m-base` | the blank paragraph above the first table deleted |
| `tr1m-cell` | `tr1m-base` | a line break and `右五ろ` added in the right cell of the fifth table |

Each table has two cells side by side. In the body of `/DocumentText`, the first four tables
have three parts each, and the fifth has five. A part starts with a record of class `0x0010`
and ends with `0x000e`; in rjtd#48 it is called a table row. Each part takes one row on the
page: one for the upper rule, one for each line of text, and one for the lower rule.

The table shows the row of each text in Ichitaro's PDF, with the first paragraph as row 1.
One row is about 16.8 pt.

| Text | `tr1m-base` | `tr1m-less` | `tr1m-cell` |
| --- | ---: | ---: | ---: |
| `段落一です。` | 1 | 1 | 1 |
| `左一`, `右一` | 4 | 3 | 4 |
| `段落二です。` | 7 | 6 | 7 |
| `左二`, `右二` | 11 | 10 | 11 |
| `段落三です。` | 15 | 14 | 15 |
| `左三`, `右三` | 17 | 16 | 17 |
| `左四`, `右四` | 21 | 20 | 21 |
| `段落四です。` | 23 | 22 | 23 |
| `左五い`, `右五い` | 25 | 24 | 25 |
| `左五ろ` (and `右五ろ` in `tr1m-cell`) | 26 | 25 | 26 |
| `左五は` | 27 | 26 | 27 |
| `段落五です。` | 29 | 28 | 29 |

So a blank paragraph next to a table takes one row: without the one above the first table,
every later text moves up by one row. The line break inside the cell adds no row. The left
cell already has text in that line.

`tr1m-less` and `tr1m-cell` were opened and saved again, so they differ from `tr1m-base` in
other streams too, for example the summary streams and the styles.

## Expected files

The expected files hold the whole body of `/DocumentText` in order, without gaps. A
script of the contributor, which is not published, read them from the files:

- `text`: a stretch of text. In these documents, each line feed (`0x000a`) outside a table
  ends a paragraph. It ends a blank paragraph if no text stands before it since the last
  line feed or the end of a table. In the cells of `tr1m-*`, it ends a line in the cell.
  This is not a general rule:
  [RFC 0002](https://github.com/OpenJTD/spec/blob/436a6fd2301373cba8100e9c82e7dd12bb15bdc1/rfc/0002-document-text.md#controls-in-context) says
  that `0x000a` alone does not define paragraph boundaries.
- `record`: the bytes from `0x001c` to `0x001f`, with the class and the length in UTF-16
  units that the record gives.
- `separator`: a single `0x000e`. In `tr1m-*`, it ends a part of a table.

`verify.py` compares `text` and `raw` with the file, but not `class` and `units`. The
distances, rows, lines and pages above are read from the PDFs. They are not in the expected
files.

## Not shown

These documents do not cover:

- blank paragraphs at the start or the end of the text, or at a page boundary
- other numbers of blank paragraphs than one between two tables
- tables with more than one row of cells, and text that wraps in a cell
- a line break in a cell when no cell has text in the next line
- blank paragraphs next to other records than those of tables and the one for the spacing
  before a paragraph
- more than two blank paragraphs in a row, and blank paragraphs with settings of their own
- other values of the spacing before a paragraph, and spacing after a paragraph
- vertical text, columns, and other line pitches or font sizes
- summary version strings other than `2026-8/Pro/Government`, which all six have

## Regenerating the documents

`br1-*` were made with a development build of version 0.62.0 of the generator, and
`pn9b-m30-s1000` with one of version 0.61.0. The public release 0.62.0 compiles
these three to the same Recipes, but they have not been regenerated with it. The commands
in the section on `lb1` to `kl1` above should work for `br1.catalog.json` and
`pn9b.catalog.json` too; compare the body of `/DocumentText`. `tr1m-*` have no Catalog, only
the steps in `hand-made.md`.
<!-- paragraph-rows: end -->
