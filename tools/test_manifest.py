"""Exercise registration and verification through their public commands."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


TOOLS = Path(__file__).resolve().parent


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.manifest = self.root / "manifest.json"
        self.manifest.write_text('{"items": []}\n', encoding="utf-8")
        (self.root / "input.bin").write_bytes(b"\x00A")
        self.record = {
            "kind": "synthetic-stream",
            "file": {"path": "input.bin"},
            "features": ["text"],
            "provenance": {"method": "Synthetic UTF-16BE text"},
            "sharing": {"distribution": "public", "basis": "Self-authored test"},
        }

    def command(self, script, *args, record=None):
        return subprocess.run(
            [sys.executable, str(TOOLS / script), "--manifest", str(self.manifest), *args],
            input=json.dumps(record) if record is not None else None,
            capture_output=True, text=True, timeout=10,
        )

    def add(self):
        result = self.command("manifest.py", "add", "-", record=self.record)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def reject(self, message):
        before = self.manifest.read_bytes()
        result = self.command("manifest.py", "add", "-", record=self.record)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(message, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertFalse((self.root / ".manifest.json.lock").exists())

    def test_missing_observations(self):
        self.record["expected_observations"] = "missing.json"
        self.reject("missing.json")

    def test_bad_pdf_hash(self):
        (self.root / "ref.pdf").write_bytes(b"%PDF-")
        self.record["reference_pdf"] = {"path": "ref.pdf", "size_bytes": 5, "sha256": "0" * 64}
        self.reject("SHA-256 mismatch")

    def test_incomplete_catalog_recipe(self):
        (self.root / "catalog.json").write_text("{}", encoding="utf-8")
        self.record["provenance"]["recipe"] = {"catalog_file": "catalog.json"}
        self.reject("catalog_file_sha256")

    def test_catalog_document_is_optional(self):
        def recipe(*sample_ids, **fields):
            catalog = {"id": "catalog", "samples": [
                {"id": sample_id, "document": {"text": sample_id}} for sample_id in sample_ids]}
            data = json.dumps(catalog).encode("utf-8")
            (self.root / "catalog.json").write_bytes(data)
            self.record["provenance"]["recipe"] = {
                "catalog_file": "catalog.json", "catalog_file_sha256": hashlib.sha256(data).hexdigest(),
                "catalog_id": "catalog", "sample_id": "A", **fields}

        recipe("A", catalog_file_sha256="0" * 64)
        self.reject("Sample Catalog SHA-256 mismatch")
        recipe("A", catalog_id="other")
        self.reject("Sample Catalog ID mismatch")
        recipe("B")
        self.reject("sample_id")
        recipe("A", "A")
        self.reject("sample_id")
        for document in ({"text": "B"}, None):
            with self.subTest(document=document):
                recipe("A", "B", document=document)
                self.reject("document mismatch")
        recipe("A", "B")
        self.assertNotIn("document", self.add()["provenance"]["recipe"])
        recipe("A", "B", document={"text": "A"})
        (self.root / "second.bin").write_bytes(b"\x00B")
        self.record["file"]["path"] = "second.bin"
        self.add()
        result = self.command("verify.py")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_field_status_paths(self):
        for path in ("/provenance/creatr", "/file/sha265", "/features/1", "/features/01",
                     "/sharing/allowed_collaborators/0", "/file/path/child"):
            with self.subTest(path=path):
                self.record["field_status"] = {path: "unknown"}
                self.reject(path)

    def test_reject_mismatched_candidate(self):
        self.record["file"]["size_bytes"] = 12
        self.record["field_status"] = {"/file/size_bytes": "unverified"}
        self.reject("size_bytes does not match")

    def test_metadata_only_keeps_unverified_hash(self):
        self.record["sharing"]["distribution"] = "metadata-only"
        self.record["file"] = {"sha256": "0" * 64}
        self.record["field_status"] = {"/file/sha256": "unverified"}
        self.assertEqual(self.add()["field_status"], self.record["field_status"])

    def test_existing_invalid_reference_prevents_replacement(self):
        self.add()
        (self.root / "input.bin").write_bytes(b"changed")
        (self.root / "second.bin").write_bytes(b"\x00B")
        self.record["file"]["path"] = "second.bin"
        self.reject("input.bin: size mismatch")

    def test_add_verify_and_select(self):
        self.record["file"]["size_bytes"] = 2
        self.record["field_status"] = {
            "/file/sha256": "unverified", "/file/size_bytes": "unverified",
            "/features/0": "unverified", "/provenance/creator": "withheld",
        }
        item = self.add()
        self.assertEqual(item["field_status"], {
            "/features/0": "unverified", "/provenance/creator": "withheld",
        })
        result = self.command("verify.py")
        self.assertEqual(result.returncode, 0, result.stderr)

        # Expected observations refer to the UUID assigned during registration.
        item["expected_observations"] = "expected.json"
        expected = {
            "schema_version": 1, "input_id": item["id"], "input_sha256": item["file"]["sha256"],
            "observations": [{"kind": "text", "byte_start": 0, "byte_end": 2, "text": "A"}],
        }
        (self.root / "expected.json").write_text(json.dumps(expected), encoding="utf-8")
        self.manifest.write_text(json.dumps({"items": [item]}), encoding="utf-8")
        result = self.command("verify.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        selected = self.command("manifest.py", "list", "--for-validation")
        self.assertEqual(selected.returncode, 0, selected.stderr)
        self.assertEqual(json.loads(selected.stdout), [item])


if __name__ == "__main__":
    unittest.main()
