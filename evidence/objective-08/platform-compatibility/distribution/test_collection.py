"""Test the boundary between a package, its independent replay and physical execution."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

from archives import PREVIOUS, REPO, BRANCH, run_metadata, unpack
from collect import validate_source
from replays import compare_inputs, revision_matrix
from resume import trial_summary


class SimulatorReturns(unittest.TestCase):
    def setUp(self):
        self.frame = {"sha256": "f" * 64, "labels": ["standard", "result"], "elapsed_s": 3.1}
        self.device = {"rendered_labels": self.frame["labels"], "resume_trials": [
            {"background_s": interval, "frames": [self.frame.copy()]} for interval in (3, 1, 8)]}

    def test_distinguishes_transient_empty_frame_from_verified_return(self):
        self.device["resume_trials"][0]["frames"].insert(0, {"sha256": "b" * 64, "labels": [], "elapsed_s": 2})
        trials = trial_summary(self.device, self.frame)
        self.assertEqual([t["frames_below_two_labels"] for t in trials], [1, 0, 0])
        self.assertEqual([t["last_labels"] for t in trials], [self.frame["labels"]] * 3)

    def test_requires_last_frame_hash_and_labels(self):
        with self.assertRaisesRegex(ValueError, "Last retained"):
            trial_summary(self.device, {"sha256": "0" * 64})
        self.device["rendered_labels"] = []
        with self.assertRaisesRegex(ValueError, "Last retained"):
            trial_summary(self.device, self.frame)

    def test_requires_ordered_observations(self):
        self.device["resume_trials"][0]["frames"].append(self.frame)
        with self.assertRaisesRegex(ValueError, "Invalid OCR"):
            trial_summary(self.device, self.frame)

    def test_safari_dom_result_does_not_confirm_webdriver_touch(self):
        safari = runpy.run_path(str(Path(__file__).with_name("verify-intel.py")))["safari"]
        touch = {"status": "unconfirmed", "method": "webdriver-single-finger-tap", "stage": "tap-6",
                 "keypad_readback": [], "reason": "TimeoutError"}
        case = {"browser": "Safari", "environment": "iPhone", "kind": "simulator", "status": "passed",
                "input_method": "visible-keypad-dom-activation", "keypad_readback": ["6", "6*", "6*7"],
                "rendered_result": "42", "canonical_result": "42", "touch": touch}
        results, frames = {"safari-iPhone.json": case}, {"safari-iPhone.png"}
        row = safari(results, frames)["iPhone"]
        self.assertEqual((row["status"], row["web_driver_touch"]), ("passed", "unconfirmed"))
        with self.assertRaisesRegex(ValueError, "DOM result"):
            safari(results, set())
        touch.update(status="passed", rendered_result="42", canonical_result="42")
        with self.assertRaisesRegex(ValueError, "WebDriver taps"):
            safari(results, frames)
        touch["keypad_readback"] = case["keypad_readback"]
        self.assertEqual(safari(results, frames)["iPhone"]["web_driver_touch"], "passed")

    def test_duplicate_archive_names_are_only_allowed_for_separate_apple_replay_attempts(self):
        def inventory(name, attempt, replay_history, second_id=2):
            run = {"head_branch": BRANCH, "head_repository": {"full_name": REPO},
                   "path": ".github/workflows/ci.yml", "run_attempt": attempt}
            data = {"artifacts": [{"name": name, "id": 1}, {"name": name, "id": second_id}]}
            with patch("archives.api", side_effect=[run, data, {"jobs": []}]):
                return run_metadata(123, replay_history=replay_history)[1]

        observed = inventory("rendered-ios-ipados", 3, True)
        self.assertEqual({row["id"] for row in observed.values()}, {1, 2})
        for key, attempt, history, identifier in [
                ("candidate-frontend", 2, True, 2), ("rendered-ios-ipados", 1, True, 2),
                ("rendered-ios-ipados", 2, False, 2), ("rendered-ios-ipados", 2, True, 1)]:
            with self.assertRaisesRegex(ValueError, "Ambiguous artifact"):
                inventory(key, attempt, history, identifier)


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

    def test_reject_duplicate_inputs(self):
        self.source["packages"].append(self.package.copy())
        with self.assertRaisesRegex(ValueError, "different package set"):
            compare_inputs("android", self.source, {"android": self.product})

    def test_reject_unrelated_workflow_before_download(self):
        with self.assertRaisesRegex(ValueError, "workflow identity"):
            unpack({"id": 1, "head_sha": self.product["source"]},
                   {"id": 2, "expired": False, "workflow_run": {"id": 3, "head_sha": self.product["source"]}})

    def test_reject_unrelated_frontend_for_apple(self):
        apple = {**self.product, "run": 1}
        frontend = {**apple, "artifact_id": 4, "packages": [{"sha256": "f" * 64}]}
        records = {"ios-ipados": apple, "frontend": frontend}
        source = {"run": "1", "source": apple["source"], "artifacts": {
            key: {"id": item["artifact_id"], "digest": item["archive_sha256"]} for key, item in records.items()},
            "binary_headers": {"version": "1.0.0"}, "frontend_tar_sha256": "f" * 64,
            "simulator_package": self.package.copy()}
        compare_inputs("ios-ipados", source, records)
        source["frontend_tar_sha256"] = "c" * 64
        with self.assertRaisesRegex(ValueError, "Safari frontend mismatch"):
            compare_inputs("ios-ipados", source, records)

    def test_refuses_earlier_release(self):
        with self.assertRaisesRegex(ValueError, "not the 1.0.0"):
            validate_source("e7088da8af732d4da2050efe400095dc8ac9127c")

    def test_device_rows_do_not_inherit_emulator_execution(self):
        previous = json.loads((PREVIOUS / "platform-matrix.json").read_bytes())
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            with patch("replays.PUBLIC", base / "platform-compatibility"):
                matrix = revision_matrix("1" * 40, {}, [])
        rows = {r["target"]: r for r in matrix["targets"]}
        self.assertEqual(set(rows), {r["target"] for r in previous["targets"]})
        for target in ("Android phone/tablet", "iOS device", "iPadOS device"):
            self.assertFalse(rows[target]["tested"])
            self.assertFalse(rows[target]["installation_verified"])


if __name__ == "__main__":
    unittest.main()
