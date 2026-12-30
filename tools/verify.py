"""Verify the corpus's integrity; does not run an engine.

Synthetic items are logical stream fragments: byte spans index the file itself.
Native items are complete CFB (OLE2) JTD files: byte spans index the stream
named by the expected file's `surface_stream` (for example `/DocumentText`),
read with the minimal compound-file reader below (standard library only).
A `reference_pdf` of an item is checked for its PDF header, size and hash only.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

from records import load_manifest, resolve_path, validate_manifest

FREE, END_OF_CHAIN = 0xFFFFFFFF, 0xFFFFFFFE


def cfb_stream(data, path):
    """The bytes of the stream at `path` ("/Name" or "/Storage/Name") in a CFB file."""
    check(data[:8] == bytes.fromhex("d0cf11e0a1b11ae1"), "not a compound file")
    sector_shift, mini_shift = struct.unpack_from("<HH", data, 30)
    check(sector_shift in (9, 12) and mini_shift == 6, "invalid compound-file sector sizes")
    sector, mini = 1 << sector_shift, 1 << mini_shift
    n_fat, first_dir, _, cutoff, first_minifat, n_minifat, first_difat, n_difat = struct.unpack_from(
        "<IIIIIIII", data, 44)
    check(n_fat <= len(data) // sector and n_difat <= len(data) // sector,
          "compound-file allocation counts exceed the file size")

    def at(index):
        return (index + 1) * sector

    difat = list(struct.unpack_from("<109I", data, 76))
    next_difat = first_difat
    for _ in range(n_difat):
        block = struct.unpack_from(f"<{sector // 4}I", data, at(next_difat))
        difat += block[:-1]
        next_difat = block[-1]
    fat = []
    for index in difat[:n_fat]:
        fat += struct.unpack_from(f"<{sector // 4}I", data, at(index))

    def chain(start, table):
        out, seen = [], set()
        while start not in (FREE, END_OF_CHAIN):
            check(start not in seen and start < len(table), "broken sector chain")
            seen.add(start)
            out.append(start)
            start = table[start]
        return out

    def read(start):
        return b"".join(data[at(i):at(i) + sector] for i in chain(start, fat))

    directory = read(first_dir)
    entries = []
    for offset in range(0, len(directory), 128):
        raw = directory[offset:offset + 128]
        name_len = struct.unpack_from("<H", raw, 64)[0]
        name = raw[:max(name_len - 2, 0)].decode("utf-16-le")
        kind = raw[66]
        left, right, child, start = struct.unpack_from("<IIII", raw, 68)[:3] + struct.unpack_from("<I", raw, 116)
        size = struct.unpack_from("<Q", raw, 120)[0]
        entries.append((name, kind, left, right, child, start, size))
    root = entries[0]
    minifat = []
    for index in chain(first_minifat, fat) if n_minifat else []:
        minifat += struct.unpack_from(f"<{sector // 4}I", data, at(index))
    ministream = read(root[5]) if root[5] != END_OF_CHAIN else b""

    def children(entry):
        found, stack, seen = {}, [entry[4]], set()
        while stack:
            index = stack.pop()
            if index == FREE or index >= len(entries):
                continue
            check(index not in seen, "broken directory sibling chain")
            seen.add(index)
            e = entries[index]
            found[e[0].upper()] = e
            stack += [e[2], e[3]]
        return found

    entry = root
    for part in [p for p in path.split("/") if p]:
        entry = children(entry).get(part.upper())
        check(entry is not None, f"no stream {path}")
    check(entry[1] == 2, f"{path} is not a stream")
    if entry[6] < cutoff:
        raw = b"".join(ministream[i * mini:(i + 1) * mini] for i in chain(entry[5], minifat))
    else:
        raw = read(entry[5])
    return raw[:entry[6]]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def checked_bytes(root, file):
    path = resolve_path(root, file["path"])
    data = path.read_bytes()
    check(len(data) == file["size_bytes"], f"{file['path']}: size mismatch")
    check(hashlib.sha256(data).hexdigest() == file["sha256"], f"{file['path']}: SHA-256 mismatch")
    return data


def verify_catalog(root, item):
    recipe = item["provenance"].get("recipe")
    if not isinstance(recipe, dict) or "catalog_file" not in recipe:
        return
    path = resolve_path(root, recipe["catalog_file"])
    catalog_bytes = path.read_bytes()
    check(hashlib.sha256(catalog_bytes).hexdigest() == recipe["catalog_file_sha256"],
          "Sample Catalog SHA-256 mismatch")
    catalog = json.loads(catalog_bytes)
    check(catalog["id"] == recipe["catalog_id"], "Sample Catalog ID mismatch")
    samples = [s for s in catalog["samples"] if s["id"] == recipe["sample_id"]]
    check(len(samples) == 1, "Sample Catalog must contain sample_id exactly once")
    if "document" in recipe:
        check(samples[0]["document"] == recipe["document"], "Sample Catalog document mismatch")


def load_expected(root, item):
    path = resolve_path(root, item["expected_observations"])
    expected = json.loads(path.read_text(encoding="utf-8"))
    check(expected["schema_version"] == 1, "unsupported expected observations schema")
    check(expected["input_id"] == item["id"], "expected observations material ID mismatch")
    return expected


def verify_observations(item, data, expected):
    check(expected["input_sha256"] == item["file"]["sha256"],
          "expected observations input SHA-256 mismatch")
    surface = data
    if item["kind"] == "native-document":
        surface = cfb_stream(data, expected["surface_stream"])
        check(hashlib.sha256(surface).hexdigest() == expected["surface_sha256"],
              "expected observations stream SHA-256 mismatch")
    for observation in expected["observations"]:
        start, end = observation["byte_start"], observation["byte_end"]
        check(0 <= start < end <= len(surface) and start % 2 == end % 2 == 0,
              f"invalid byte span [{start}, {end})")
        span = surface[start:end]
        check("text" in observation or "raw" in observation,
              f"expected text or raw bytes at offset {start}")
        if "raw" in observation:
            check(span.hex() == observation["raw"], f"raw bytes mismatch at offset {start}")
        if observation["kind"] in ("inline", "skipped-inline"):
            check(span.startswith(b"\x00\x1d") and span.endswith(b"\x00\x1e"),
                  f"invalid inline delimiters at offset {start}")
            span = span[2:-2]
        if "text" in observation:
            check(span.decode("utf-16-be") == observation["text"],
                  f"text mismatch at offset {start}")


def verify_manifest(manifest, root, *, public):
    validate_manifest(manifest, root, public=public)
    counts = {"synthetic-stream": 0, "native-document": 0, "metadata-only": 0, "pdf": 0}
    for item in manifest["items"]:
        try:
            file = item.get("file", {})
            expected = load_expected(root, item) if "expected_observations" in item else None
            if "path" in file:
                data = checked_bytes(root, file)
                if expected is not None:
                    verify_observations(item, data, expected)
                counts[item["kind"]] += 1
            else:
                counts["metadata-only"] += 1
            if "reference_pdf" in item:
                data = checked_bytes(root, item["reference_pdf"])
                check(data.startswith(b"%PDF-"), "invalid reference PDF header")
                counts["pdf"] += 1
            verify_catalog(root, item)
        except (ValueError, OSError, KeyError, TypeError, AssertionError, struct.error) as exc:
            raise ValueError(f"{item['id']}: {exc}") from exc
    return counts


def verify(manifest_path, *, public):
    counts = verify_manifest(load_manifest(manifest_path), manifest_path.parent, public=public)
    print(f"Verified {counts['synthetic-stream']} synthetic stream fixtures, "
          f"{counts['native-document']} native documents, {counts['metadata-only']} metadata records, "
          f"and {counts['pdf']} reference PDFs. Engine validation is separate.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path(__file__).resolve().parents[1] / "manifest.json")
    parser.add_argument("--audience", choices=("public", "private"), default="public")
    args = parser.parse_args()
    try:
        verify(args.manifest.resolve(), public=args.audience == "public")
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"error: {exc}\n")


if __name__ == "__main__":
    main()
