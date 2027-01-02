# OpenJTD corpus

Public validation inputs, Markdown indexes, and manifests for external
documents. Include files only when redistribution is permitted and recorded.
External documents retain their original terms; inclusion does not relicense
them under Apache-2.0.

The initial [manifest](manifest.json) contains two self-generated synthetic
DocumentText stream fragments with expected low-level text observations. These two
are not complete JTD files, not native-authored documents, and not evidence of
independent reproduction with Tika JTD+. No local real-world sample is included.
Our authored fixtures, expected results, and documentation use Apache-2.0.

See the draft [manifest format](MANIFEST.md), [reproduction procedure](REPRODUCE.md),
and [shared research policy](https://github.com/OpenJTD/spec/blob/main/RESEARCH-POLICY.md).
Run `python3 tools/verify.py` to verify hashes, sizes, and byte-span expectations.
That check verifies corpus integrity, not an engine's parser behavior.

<!-- native-documents: begin -->
The manifest also contains three native JTD documents saved by Ichitaro 2026
(`samples/native/`), each with Ichitaro's own PDF of it: a controlled set in
which the experiment changes one variable (no ruby, or one ruby annotation
with a reading of 5 or 7 characters). They were generated from a Sample
Catalog (the three samples are published as `samples/native/rb15.catalog.json`)
by the contributor's macro-driven sample generator,
[openjtd-specimens](https://github.com/SH1R4S4G1/openjtd-specimens), with self-authored body text. The documents, the Catalog, the expected
observations and the PDFs are published under Apache-2.0, except the font
subset embedded in the PDFs, which stays under its provider's terms. Their
expected observations are rjtd text-map spans of `/DocumentText`; see
[REPRODUCE.md](REPRODUCE.md).
<!-- native-documents: end -->

<!-- long-text-and-line-end: begin -->
`samples/native/long-text/` and `samples/native/line-end/` hold 37 native
documents saved by Ichitaro 2026, each with Ichitaro's own PDF. They were made
for the rjtd issues
[#31](https://github.com/OpenJTD/rjtd/issues/31),
[#32](https://github.com/OpenJTD/rjtd/issues/32),
[#34](https://github.com/OpenJTD/rjtd/issues/34),
[#35](https://github.com/OpenJTD/rjtd/issues/35) and
[#41](https://github.com/OpenJTD/rjtd/issues/41): 16 documents of 32,767 to
60,000 UTF-16 units, most of them stored in two or three parts, and 21 short
ones for line-end behavior (punctuation and ruby). 35 were generated from Sample
Catalogs, which are in the same folders, and two were made by hand. The text is
self-authored. The documents, the Catalogs, the expected observations and the
PDFs are published under Apache-2.0, except the font subsets embedded in the
PDFs, which stay under their provider's terms. The expected observations are read
from the stream bytes, not from an engine; see [REPRODUCE.md](REPRODUCE.md).
<!-- long-text-and-line-end: end -->

<!-- line-breaking-settings: begin -->
`samples/native/line-breaking-settings/` holds 25 short native documents saved by
Ichitaro 2026, each with Ichitaro's own PDF. They show how the settings for Japanese
line breaking are stored in `/DocumentViewStyles`, and were made for
[rjtd#41](https://github.com/OpenJTD/rjtd/issues/41) and
[spec#3](https://github.com/OpenJTD/spec/pull/3). 22 were generated from two Sample
Catalogs, which are in the same folder, and three were made by hand. The text is
self-authored. The documents, the Catalogs, the expected observations and the PDFs
are published under Apache-2.0, except the font subsets embedded in the PDFs, which
stay under their provider's terms. The expected observations are read from the stream
bytes, not from an engine; see [REPRODUCE.md](REPRODUCE.md).
<!-- line-breaking-settings: end -->

<!-- paragraph-rows: begin -->
`samples/native/paragraph-rows/` holds six native documents saved by Ichitaro 2026,
each with Ichitaro's own PDF. In these documents, the PDFs show how many rows the
paragraphs, the blank paragraphs and the rows of ruled tables take. Three are the
examples in [rjtd#46](https://github.com/OpenJTD/rjtd/issues/46); they were generated
from two Sample Catalogs, which are in the same folder. The other three were made by hand
for [rjtd#48](https://github.com/OpenJTD/rjtd/pull/48). The text is self-authored. The
documents, the Catalogs, the steps, the expected observations and the PDFs are published under Apache-2.0, except the font subsets embedded in the PDFs, which
stay under their provider's terms. The expected observations are read from the stream
bytes, not from an engine; see [REPRODUCE.md](REPRODUCE.md).
<!-- paragraph-rows: end -->

## Manifest tools

Run from the corpus checkout:

```sh
python3 tools/manifest.py get rb15-half
python3 tools/manifest.py list --for-validation
python3 tools/verify.py
```

To register a material, prepare a JSON object with its `kind`, `provenance`,
`sharing`, and other applicable fields. Include `file.path` for a stored
file. Run `python3 tools/manifest.py add /path/to/record.json` (or use `-`
to read the record from stdin). The command assigns a UUIDv4 and computes
the stored file's hash and size. Before replacing the manifest, it runs the
same integrity checks as `verify.py` on all records, including any referenced
PDFs, catalogs, and observations. A failed check leaves the manifest unchanged.
When working with a private corpus, pass `--audience private` before the subcommand.

For a new material, omit `expected_observations` during registration. Use the
returned ID as `input_id` in the observations JSON, add its relative path to
the registered record, then run `python3 tools/verify.py` before committing.

Projects can pin a corpus commit and read `list --for-validation` as JSON in
their CI. The command selects records with a stored input and expected
observations whose file and observation references are not marked unverified.
Use `list` to see all records. Resolve the selected paths from the pinned
corpus directory and run the project's own parser comparison. Report missing
or unsupported inputs as unavailable. The corpus workflows check fixture integrity.

See [the manifest format and examples](MANIFEST.md).
