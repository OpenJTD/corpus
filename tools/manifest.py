"""Register or look up corpus material records using only the standard library."""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from uuid import uuid4


DEFAULT_MANIFEST = Path(__file__).resolve().parents[1] / "manifest.json"
KINDS = {"native-document", "synthetic-stream"}
DISTRIBUTIONS = {"public", "collaborators-only", "metadata-only"}
VALIDATION_FIELDS = ("/file", "/file/path", "/file/sha256", "/file/size_bytes", "/expected_observations")
MISSING = object()


def load_manifest(path):
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_path(root, value):
    if (not isinstance(value, str) or any(part in ("", ".", "..") for part in value.split("/"))
            or any(char in value for char in "\\:\x00")):
        raise ValueError(f"invalid repository-relative path: {value!r}")
    root = root.resolve()
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"path leaves the manifest directory: {value!r}")
    return path


def nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def nonempty_strings(value):
    return isinstance(value, list) and all(nonempty_text(entry) for entry in value)


def validate_file(file, root, *, stored):
    if not isinstance(file, dict):
        raise ValueError("file information must be an object")
    if stored:
        for key in ("path", "sha256", "size_bytes"):
            if key not in file:
                raise ValueError(f"stored file requires {key}")
        resolve_path(root, file["path"])
    elif "path" in file:
        raise ValueError("metadata-only records cannot have a file path")
    if "sha256" in file and (not isinstance(file["sha256"], str)
                              or not re.fullmatch(r"[0-9a-f]{64}", file["sha256"])):
        raise ValueError("sha256 must contain 64 lowercase hexadecimal digits")
    if "size_bytes" in file and (type(file["size_bytes"]) is not int or file["size_bytes"] < 0):
        raise ValueError("size_bytes must be a nonnegative integer")


def field_at(item, pointer):
    if not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
        raise ValueError(f"invalid field pointer: {pointer!r}")
    value = item
    for part in pointer[1:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            value = value.get(key, MISSING)
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", key) and int(key) < len(value):
            value = value[int(key)]
        else:
            return MISSING
    return value


def validate_item(item, root, *, public):
    if not isinstance(item, dict) or not nonempty_text(item.get("id")):
        raise ValueError("each item requires a nonempty id")
    if item.get("kind") not in KINDS:
        raise ValueError("kind must be native-document or synthetic-stream")
    if "native_authored" in item and type(item["native_authored"]) is not bool:
        raise ValueError("native_authored must be a boolean")
    if "features" in item and not nonempty_strings(item["features"]):
        raise ValueError("features must be a list of nonempty strings")

    provenance = item.get("provenance")
    if not isinstance(provenance, dict) or not nonempty_text(provenance.get("method")):
        raise ValueError("provenance.method is required")
    for key in ("creator", "authoring_version", "source_url", "original_filename"):
        if key in provenance and not nonempty_text(provenance[key]):
            raise ValueError(f"provenance.{key} must be a nonempty string")
    recipe = provenance.get("recipe")
    if isinstance(recipe, dict) and "catalog_file" in recipe:
        resolve_path(root, recipe["catalog_file"])

    sharing = item.get("sharing")
    if not isinstance(sharing, dict) or not nonempty_text(sharing.get("basis")):
        raise ValueError("sharing.basis is required")
    distribution = sharing.get("distribution")
    if distribution not in DISTRIBUTIONS:
        raise ValueError("invalid sharing.distribution")
    for key in ("rights_holder", "license", "derived_output_permission"):
        if key in sharing and not nonempty_text(sharing[key]):
            raise ValueError(f"sharing.{key} must be a nonempty string")
    collaborators = sharing.get("allowed_collaborators", [])
    if not nonempty_strings(collaborators):
        raise ValueError("sharing.allowed_collaborators must be a list of nonempty strings")
    if distribution == "collaborators-only" and not collaborators:
        raise ValueError("collaborators-only material requires sharing.allowed_collaborators")
    if public and (distribution == "collaborators-only" or collaborators):
        raise ValueError("collaborator-only information cannot appear in a public manifest")

    stored = distribution != "metadata-only"
    if stored or "file" in item:
        validate_file(item.get("file"), root, stored=stored)
    if "reference_pdf" in item:
        validate_file(item["reference_pdf"], root, stored=True)
    if "expected_observations" in item:
        resolve_path(root, item["expected_observations"])

    statuses = item.get("field_status", {})
    if not isinstance(statuses, dict):
        raise ValueError("field_status must map field pointers to statuses")
    for pointer, status in statuses.items():
        value = field_at(item, pointer)
        if status == "unverified":
            if value is MISSING or value is None:
                raise ValueError(f"{pointer}: unverified requires a candidate value")
        elif status in ("unknown", "withheld"):
            if value is not MISSING:
                raise ValueError(f"{pointer}: {status} requires omitting the value")
        else:
            raise ValueError(f"{pointer}: invalid field status {status!r}")


def validate_manifest(manifest, root, *, public=False):
    if not isinstance(manifest, dict) or set(manifest) != {"items"} or not isinstance(manifest["items"], list):
        raise ValueError("manifest must contain only an items array")
    seen = set()
    paths = set()
    for index, item in enumerate(manifest["items"]):
        try:
            validate_item(item, root, public=public)
            if item["id"] in seen:
                raise ValueError("duplicate material ID")
            seen.add(item["id"])
            if "path" in item.get("file", {}):
                path = resolve_path(root, item["file"]["path"])
                if path in paths:
                    raise ValueError("file path is already registered")
                paths.add(path)
        except (ValueError, TypeError) as exc:
            label = item.get("id", index) if isinstance(item, dict) else index
            raise ValueError(f"item {label!r}: {exc}") from exc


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
            file.update(fingerprint)
        manifest["items"].append(record)
        validate_manifest(manifest, root, public=public)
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
