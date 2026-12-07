"""Offline checks for known evidence gaps and identity mismatches in Objective 07."""

import hashlib
import json
import runpy
import unittest
from copy import deepcopy
from pathlib import Path

CHECKS = runpy.run_path(str(Path(__file__).with_name("cross-run.py")))
EVIDENCE = Path(__file__).resolve().parents[1]
SOURCE = "50deaefb61cffbbd3b0a7f8369765798c5b0eda7"


def read(name):
    return json.loads((EVIDENCE / name).read_bytes())


class CrossRunTests(unittest.TestCase):
    def test_mixed_ipad_suite_credits_only_its_verified_safari_subtest(self):
        directory = "ios-ipados/replay-47841943715"
        item = read(f"{directory}/replay.json")
        details = {**item["safari"], **item["xcui"]}
        frame = "xcui-iPad-safari.png"
        self.assertEqual(
            hashlib.sha256((EVIDENCE / directory / frame).read_bytes()).hexdigest(),
            item["screenshots"][frame]["sha256"],
        )
        ipad = CHECKS["apple_observations"](item["smoke"], details, "iPad", {frame})
        self.assertEqual(
            (ipad["xcuitest"]["aggregate_status"], ipad["xcuitest"]["xcodebuild_exit"]), ("failed", 65)
        )
        self.assertFalse(ipad["native_control"])
        self.assertTrue(ipad["xcuitest"]["safari_tap_confirmed"])
        self.assertEqual(ipad["safari_method"], "XCUITest tap")
        self.assertTrue(ipad["webdriver_dom_result"])
        self.assertEqual(ipad["webdriver_touch_status"], "unconfirmed")
        self.assertFalse(CHECKS["apple_observations"](item["smoke"], details, "iPad")["safari_touch"])
        damaged = deepcopy(details)
        damaged["xcui-iPad.json"]["surfaces"]["safari"]["keypad_readback"].pop()
        self.assertFalse(
            CHECKS["apple_observations"](item["smoke"], damaged, "iPad", {frame})["safari_touch"]
        )

    def test_historical_serde_lock_is_not_equivalent(self):
        self.assertFalse(CHECKS["equivalent"](SOURCE, "c1685da886a812a6c99e43708e478a227ba8fb49"))
        self.assertTrue(CHECKS["equivalent"](SOURCE, "a67c5860514a673e77e902000549000d45c2dfa7"))

    def test_foreground_replay_can_credit_only_the_ipad_native_case(self):
        commit = "ac7008f92bc6c4e3562645e36e2381adbb471212"
        self.assertFalse(CHECKS["equivalent"](SOURCE, commit))
        self.assertTrue(CHECKS["equivalent"](SOURCE, commit, isolated_ipad_replay=True))
        directory = "ios-ipados/replay-47847167640"
        frame = "xcui-iPad-native.png"
        item = read(f"{directory}/replay.json")
        self.assertEqual(
            hashlib.sha256((EVIDENCE / directory / frame).read_bytes()).hexdigest(),
            item["screenshots"][frame]["sha256"],
        )
        self.assertEqual(item["smoke"], {})
        self.assertEqual(item["safari"], {})
        self.assertEqual(item["source"], read("ios-ipados/replay-47841943715/source.json"))
        details = item["xcui"]
        receipt = details["xcui-iPad.json"]
        self.assertEqual(receipt, read(f"{directory}/xcui-iPad.json"))
        verified = CHECKS["apple_observations"]({}, details, "iPad", {frame})
        self.assertTrue(verified["native_control"])
        self.assertFalse(verified["lifecycle"])
        self.assertFalse(verified["safari_result"])
        self.assertFalse(CHECKS["apple_observations"]({}, details, "iPad")["native_control"])
        receipt["status"], receipt["xcodebuild_exit"] = "failed", 65
        self.assertFalse(CHECKS["apple_observations"]({}, details, "iPad", {frame})["native_control"])

    def test_safari_dom_and_native_labels_do_not_establish_touch(self):
        item = read("ios-ipados/replay-47834795587/replay.json")
        iphone = CHECKS["apple_observations"](item["smoke"], item["safari"], "iPhone")
        ipad = CHECKS["apple_observations"](item["smoke"], item["safari"], "iPad")
        self.assertTrue(iphone["lifecycle"])
        self.assertTrue(iphone["safari_result"])
        self.assertEqual(iphone["safari_method"], "visible-keypad-dom-activation")
        self.assertFalse(iphone["safari_touch"])
        self.assertFalse(iphone["native_control"])
        self.assertFalse(ipad["safari_result"])

    def test_android_result_requires_keyboard_recovery(self):
        replay = read("android/replay-47834740005-android.json")
        self.assertTrue(CHECKS["android"](replay["results"]))
        measured = deepcopy(replay["results"])
        geometry = measured["android-insets.json"]
        geometry["restored_webview"] = geometry["webview_with_keyboard"]
        self.assertFalse(CHECKS["android"](measured))

    def test_apk_substitution_invalidates_otherwise_successful_replay(self):
        replay = read("android/replay-47834740005-android.json")
        inp = replay["verified_original_packages"]
        entry = {
            "platform": "android",
            "source": inp["source"],
            "job": inp["job"],
            "archive_id": inp["archive_id"],
            "archive_digest": inp["archive_digest"],
            "packages": deepcopy(inp["packages"]),
        }
        next(p for p in entry["packages"] if p["name"].endswith(".apk"))["sha256"] = "0" * 64
        self.assertFalse(CHECKS["replay_android_linux"](replay, entry, SOURCE))


if __name__ == "__main__":
    unittest.main()
