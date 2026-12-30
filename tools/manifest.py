"""Register or look up corpus material records using only the standard library."""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

from records import load_manifest, resolve_path, validate_manifest
from verify import verify_manifest


DEFAULT_MANIFEST = Path(__file__).resolve().parents[1] / "manifest.json"
VALIDATION_FIELDS = ("/file", "/file/path", "/file/sha256", "/file/size_bytes", "/expected_observations")


def file_fingerprint(path):
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return {"sha256": digest.hexdigest(), "size_bytes": size}


def selectable_for_validation(item):
    statuses = item.get("field_status", {})
    return ("path" in item.get("file", {}) and "expected_observations" in item
            and all(statuses.get(pointer) != "unverified" for pointer in VALIDATION_FIELDS))


def add_record(manifest_path, record, *, public):
    if not isinstance(record, dict) or "id" in record:
        raise ValueError("registration needs a record object without an id")
    lock_path = manifest_path.with_name(f".{manifest_path.name}.lock")
    with lock_path.open("x", encoding="utf-8"):
        pass
    temp_path = None
    try:
        root = manifest_path.parent
        manifest = load_manifest(manifest_path)
        validate_manifest(manifest, root, public=public)
        record = {"id": str(uuid4()), **record}
        file = record.get("file")
        if isinstance(file, dict) and "path" in file:
            fingerprint = file_fingerprint(resolve_path(root, file["path"]))
            for key, value in fingerprint.items():
                if key in file and file[key] != value:
                    raise ValueError(f"file.{key} does not match {file['path']}")
            record["file"] = {**fingerprint, **file}
            statuses = record.get("field_status")
            if isinstance(statuses, dict):
                record["field_status"] = statuses.copy()
                for key in fingerprint:
                    pointer = f"/file/{key}"
                    if statuses.get(pointer) == "unverified":
                        del record["field_status"][pointer]
        manifest["items"].append(record)
        verify_manifest(manifest, root, public=public)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=root, delete=False) as output:
            temp_path = Path(output.name)
            json.dump(manifest, output, indent=2, ensure_ascii=False)
            output.write("\n")
        os.replace(temp_path, manifest_path)
        temp_path = None
        return record
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        lock_path.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--audience", choices=("public", "private"), default="public")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("add", help="register a new material").add_argument("record", help="JSON file or - for stdin")
    commands.add_parser("get", help="look up a material by ID").add_argument("id")
    commands.add_parser("list", help="list material records").add_argument(
        "--for-validation", action="store_true", help="select records with usable inputs and expected observations")
    args = parser.parse_args()
    try:
        path = args.manifest.resolve()
        public = args.audience == "public"
        if args.command == "add":
            record = json.load(sys.stdin) if args.record == "-" else load_manifest(Path(args.record))
            result = add_record(path, record, public=public)
        else:
            manifest = load_manifest(path)
            validate_manifest(manifest, path.parent, public=public)
            result = manifest["items"]
            if args.command == "get":
                result = next((item for item in result if item["id"] == args.id), None)
                if result is None:
                    raise ValueError(f"unknown material ID: {args.id!r}")
            elif args.for_validation:
                result = [item for item in result if selectable_for_validation(item)]
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"error: {exc}\n")


if __name__ == "__main__":
    main()
