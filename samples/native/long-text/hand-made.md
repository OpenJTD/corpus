# Documents made by hand: `lb2-pair-a` and `lb2-pair-b`

The generator (v0.62.0) does not accept characters outside the Basic Multilingual
Plane, so these two documents were made by hand in Ichitaro 2026 from `lb2-mark-a.jtd`
and `lb2-mark-b.jtd`, which are in this folder.

For `lb2-pair-a`:

1. Open `lb2-mark-a.jtd`.
2. Find the only place with `■■■■■■■■` (search for `■`).
3. Select exactly these eight characters and paste `𠮷𠮷𠮷𠮷` (four times U+20BB7)
   over them. Change nothing else, and add no line break.
4. Save as `lb2-pair-a.jtd` with ［ファイル］→［名前を付けて保存］ (File → Save As).
5. Export as `lb2-pair-a.pdf` using Ichitaro's built-in PDF save feature.

For `lb2-pair-b`, do the same with `lb2-mark-b.jtd` and the names `lb2-pair-b.jtd`
and `lb2-pair-b.pdf`.

Four characters of two UTF-16 units each replace eight characters of one unit,
so the text keeps its length of 40,000 units.
