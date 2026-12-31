# Documents made by hand: `ks3m-base`, `ks3mr-changed` and `ks3mr-restored`

These three documents show what Ichitaro 2026 stores when the two lists are changed in
the dialog and then changed back. The generator can only set the lists of a new
document, so they were made by hand.

`ks3m-base`:

1. Open a new document and type `あいう`.
2. Open ［書式］→［文書スタイル］, select the tab ［体裁］, change nothing and choose ［OK］.
3. Save as `ks3m-base.jtd` with ［ファイル］→［名前を付けて保存］.

`ks3mr-changed`:

1. Close the document and open `ks3m-base.jtd` again.
2. In the same tab, remove `。` (U+3002, right after the first character `、`) from
   ［行頭禁則文字］, and add `い` at the end of ［行末禁則文字］. Change nothing else and
   choose ［OK］.
3. Save as `ks3mr-changed.jtd`.

`ks3mr-restored`:

1. Close the document and open `ks3mr-changed.jtd` again.
2. In the same tab, type `。` back right after `、` in ［行頭禁則文字］, and remove `い` from
   the end of ［行末禁則文字］. Change nothing else and choose ［OK］.
3. Save as `ks3mr-restored.jtd`.

Each document was also exported from Ichitaro as a PDF.
