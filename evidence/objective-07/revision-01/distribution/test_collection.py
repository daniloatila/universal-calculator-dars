"""Test the boundary between a package, its independent replay and physical execution."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from archives import PUBLIC
from collect import validate_source
from replays import compare_inputs, revision_matrix


class SourceBoundReplay(unittest.TestCase):
    def setUp(self):
        self.package = {"name": "example.apk", "bytes": 21, "sha256": "a" * 64}
        self.product = {"source": "1" * 40, "run_url": "https://example.test/run/1",
                        "artifact_id": 3, "archive_sha256": "sha256:" + "b" * 64,
                        "packages": [self.package]}
        self.source = {"source": self.product["source"], "target": "android", "run": self.product["run_url"],
                       "archive_id": 3, "archive_digest": self.product["archive_sha256"],
                       "packages": [self.package.copy()]}

    def test_exact_android_input(self):
        compare_inputs("android", self.source, {"android": self.product})

    def test_reject_mismatched_archive_or_source(self):
        for key, value in (("archive_digest", "sha256:" + "c" * 64), ("archive_id", 4), ("source", "2" * 40)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare_inputs("android", {**self.source, key: value}, {"android": self.product})

    def test_reject_unrelated_package_hash(self):
        self.source["packages"][0]["sha256"] = "3" * 64
        with self.assertRaises(ValueError):
            compare_inputs("android", self.source, {"android": self.product})

    def test_refuses_earlier_release(self):
        with self.assertRaisesRegex(ValueError, "not the 0.9.1"):
            validate_source("7ee67b97700c20831b0e92ecb8d55f0ba258443f")

    def test_device_rows_do_not_inherit_emulator_execution(self):
        previous = json.loads((PUBLIC.parent / "platform-matrix.json").read_bytes())
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "platform-matrix.json").write_text(json.dumps(previous), encoding="utf-8")
            with patch("replays.PUBLIC", base / "revision-01"):
                matrix = revision_matrix("1" * 40, {}, [])
        rows = {r["target"]: r for r in matrix["targets"]}
        self.assertEqual(set(rows), {r["target"] for r in previous["targets"]})
        for target in ("Android phone/tablet", "iOS device", "iPadOS device"):
            self.assertFalse(rows[target]["tested"])
            self.assertFalse(rows[target]["installation_verified"])


if __name__ == "__main__":
    unittest.main()
