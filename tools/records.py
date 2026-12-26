"""Shared structure and field checks for corpus records."""

import json
import re


KINDS = {"native-document", "synthetic-stream"}
DISTRIBUTIONS = {"public", "collaborators-only", "metadata-only"}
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


# Status targets are a closed set, including optional values omitted for privacy.
FILE_FIELDS = {"path", "sha256", "size_bytes"}
STATUS_FIELDS = {
    "": {"id", "kind", "native_authored", "features", "file", "provenance", "sharing",
         "expected_observations", "reference_pdf"},
    "/file": FILE_FIELDS,
    "/reference_pdf": FILE_FIELDS | {"license", "method", "note", "document_information", "embedded_fonts"},
    "/provenance": {"method", "creator", "authoring_version", "source_url", "original_filename",
                    "recipe", "created_on", "changed_variable", "notes"},
    "/provenance/recipe": {"catalog_file", "catalog_file_sha256", "catalog_id", "sample_id", "document", "note"},
    "/sharing": {"distribution", "basis", "rights_holder", "license", "allowed_collaborators",
                 "derived_output_permission"},
}
STATUS_ARRAYS = {"/features", "/sharing/allowed_collaborators", "/reference_pdf/embedded_fonts"}


def field_at(item, pointer):
    parent, slash, name = pointer.rpartition("/")
    if parent in STATUS_ARRAYS:
        values = field_at(item, parent)
        if (not isinstance(values, list) or not re.fullmatch(r"0|[1-9][0-9]*", name)
                or int(name) >= len(values)):
            raise ValueError(f"invalid array index: {pointer!r}")
        return values[int(name)]
    if not slash or name not in STATUS_FIELDS.get(parent, ()):
        raise ValueError(f"unsupported field pointer: {pointer!r}")
    value = item
    for key in pointer[1:].split("/"):
        if not isinstance(value, dict):
            raise ValueError(f"invalid field pointer: {pointer!r}")
        if key not in value:
            return MISSING
        value = value[key]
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
