# Corpus manifest format

`manifest.json` contains an `items` array. The manifest and tools travel
together. When comparing results or reproducing an RFC observation, pin the
corpus commit and use the tools and inputs from that commit.

| Key | Requirement | Meaning |
| --- | --- | --- |
| `items` | Required | Array of material records |
| `id` | Required | Stable material identifier. The registration tool gives new records a UUIDv4. Existing IDs remain valid. |
| `kind` | Required | `native-document` is a complete document, from which the verifier reads a named stream. `synthetic-stream` is a byte fragment read directly. |
| `native_authored`, `features` | Optional | Whether the original application authored the fixture, and features the fixture covers |
| `file.path`, `file.sha256`, `file.size_bytes` | Required for a stored file | Path relative to the manifest directory, SHA-256 of the whole file, and file size in bytes |
| `provenance.method` | Required | How the material was created or acquired |
| `provenance.creator`, `provenance.authoring_version` | Optional | Creator and version of the authoring application |
| `provenance.source_url`, `provenance.recipe`, `provenance.original_filename` | Optional | Source link, reproduction recipe, and original filename when needed as provenance |
| `sharing.distribution`, `sharing.basis` | Required | `public`, `collaborators-only`, or `metadata-only`, and the basis for sharing with that audience |
| `sharing.rights_holder`, `sharing.license` | Where applicable | Rights holder and applicable terms |
| `sharing.allowed_collaborators` | Required for `collaborators-only` | Collaborators permitted to access the file |
| `sharing.derived_output_permission` | Where applicable | Terms for derived outputs such as PDFs and extracted text |
| `expected_observations`, `reference_pdf` | Optional | Relative path to expected observation JSON, and metadata for a reference PDF with its own path, SHA-256, size and applicable rights |
| `field_status` | Optional | Status by JSON Pointer, such as `/provenance/authoring_version` |

Keep the ID when moving a file or correcting metadata. Register a different file
used in validation as a new material at its own path. Each stored path belongs
to one record. Keep a metadata-only record's ID if access to that same material
later becomes available. A display name can come from the basename of
`file.path`. In an RFC, cite the material ID and a line link to the reviewed
manifest commit.

A `metadata-only` record has no `file.path`. It can include a permitted hash
or size, or omit `file` entirely. Use the same format in each corpus and
record only information that may be shared with its audience. Record the basis
and scope of permission, including separate terms for derived outputs.
A source URL or access to a file does not grant republication rights.

## Sample Catalog recipes

A `provenance.recipe` with a `catalog_file` also needs `catalog_file_sha256`,
`catalog_id`, and `sample_id`. The verifier checks the hash and ID of the
Catalog, and that exactly one sample in it has that `sample_id`.

`document` is optional. It is a copy of the `document` of that sample, and the
verifier compares the two when it is present. Omit it for long texts, so that
the manifest does not repeat them. Without it, the verifier cannot detect a
`sample_id` that points to the wrong sample in the same Catalog, so check the
ID against the Catalog before registering the record.

## Field status

Use a JSON Pointer relative to the record. The supported paths are listed in
`STATUS_FIELDS` in [tools/records.py](tools/records.py). A known optional
field can be absent even when its parent is absent, as in `/file/sha256` on
a metadata-only record. For `features`, `sharing.allowed_collaborators`, and
`reference_pdf.embedded_fonts`, an index must name an existing element.
For example, `/features/0` can mark the first feature as unverified. Typos,
out-of-range indices, and undeclared extension paths are rejected.

When `add` reads a stored file, it rejects any supplied hash or size that
differs from the computed value. On success it clears `unverified` only for
`/file/sha256` and `/file/size_bytes`. Other statuses and metadata-only
candidates are preserved. The `verify`, `get`, and `list` operations are read-only.

### Examples

- `unverified` accompanies a disclosed candidate value. The [candidate version
  example](examples/candidate/manifest.json) keeps the reported Ichitaro version
  and marks it unverified.
- `unknown` marks an absent value that is not known.
- `withheld` marks an absent value that is known but cannot be shared in this
  record. [Public view](examples/sharing/public/manifest.json) and
  [collaborator view](examples/sharing/private/manifest.json) show the same
  fictional material. The public record omits the original filename and hash,
  and shows the statuses because the fictional permission allows them. The
  collaborator record stores the values and a permitted test fixture. Omit the
  status or the entire public record if that disclosure is also restricted.

The examples use fictional metadata and self-authored synthetic bytes. Actual
private records belong in the private corpus. A contributor reviews sharing
permission before registering material. The verifier checks structure and
integrity and does not determine whether disclosure is permitted.
