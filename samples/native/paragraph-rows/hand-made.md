# Documents made by hand: `tr1m-base`, `tr1m-less` and `tr1m-cell`

These three documents show how many rows blank paragraphs take next to a ruled table,
and what a line break inside a cell does. Before version 0.64.0, the generator could not
make tables without a paragraph of full-width spaces above and below them, so these
documents were made in the window of Ichitaro 2026. An AI assistant operated the window for
the contributor.

`tr1m-base`:

1. Open a new document (40 characters × 40 lines, margins of 30 mm) and paste 29 lines. Line 1 is `段落一です。`, line 7 `段落二です。`,
   line 15 `段落三です。`, line 23 `段落四です。` and line 29 `段落五です。`. The other lines are
   empty, and there is no line break after line 29.
2. Choose ［罫線開始/終了］ and draw five tables, at lines 3–5, 10–12, 16–18, 20–22 and
   24–28. For each table, press Enter at the left end of its first line. Move with the
   arrow keys to 40 on the ruler, the middle of the line, and press Tab; this adds the
   vertical rule. Then move to 60 on the ruler in the last line of the table and press
   Enter.
3. Choose ［罫線開始/終了］ again and type the text of the cells: `左一` and `右一` in line 4,
   `左二` and `右二` in line 11, `左三` and `右三` in line 17, `左四` and `右四` in line 21. In
   the left cell of the fifth table, type `左五い`, Enter, `左五ろ`, Enter, `左五は` from
   line 25, and in its right cell type `右五い` in line 25.
4. Save as `tr1m-base.jtd`.

`tr1m-less`:

1. Close the document and open `tr1m-base.jtd` again.
2. Put the cursor in line 2, the blank paragraph above the first table, and press Delete
   once.
3. Save as `tr1m-less.jtd`.

`tr1m-cell`:

1. Close the document and open `tr1m-base.jtd` again.
2. In the right cell of the fifth table, put the cursor after `右五い`, press Enter once and
   type `右五ろ`.
3. Save as `tr1m-cell.jtd`.

Each document was exported from Ichitaro as a PDF after it was saved, with page numbers,
and closed without saving it again.
