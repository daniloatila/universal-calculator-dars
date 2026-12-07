"""Check the installed Android WebView against real system bar and soft keyboard geometry."""
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from xml.etree import ElementTree as ET

from PIL import Image

PACKAGE = "io.github.daniloatila.dars"
BOUNDS = r"\[\s*(-?\d+),\s*(-?\d+)\s*\]\s*\[\s*(-?\d+),\s*(-?\d+)\s*\]"
LONG_RECT = r"Rect\(\s*(-?\d+),\s*(-?\d+)\s+-\s+(-?\d+),\s*(-?\d+)\s*\)"
OBSERVED = {}


def adb(*args):
    return subprocess.check_output(["adb", *args], timeout=18)


def rectangles():
    display = adb("shell", "dumpsys", "window", "displays").decode(errors="replace")
    bars = {}
    observed = []
    for line in display.splitlines():
        if "InsetsSource" not in line:
            continue
        kind = re.search(r"\b(?:mType|type)\s*[=:]\s*([A-Za-z]+)", line)
        visible = re.search(r"\b(?:mVisible|visible)\s*[=:]\s*(true|false)\b", line)
        frame = re.search(r"\b(?:mFrame|frame)\s*[=:]\s*" + BOUNDS, line)
        if not frame:
            frame = re.search(r"\b(?:mFrame|frame)\s*[=:]\s*" + LONG_RECT, line)
        if not (kind and frame and visible):
            continue
        rect = list(map(int, frame.groups()))
        entry = {"type": kind[1], "frame": rect, "visible": visible[1] == "true"}
        if entry not in observed:
            observed.append(entry)
        if entry["visible"] and rect[2] > rect[0] and rect[3] > rect[1] and kind[1] in ("statusBars", "navigationBars", "ime"):
            bars[kind[1]] = rect
    OBSERVED["insets_source_count"] = display.count("InsetsSource")
    OBSERVED["parsed_sources"] = observed
    return bars


def webview_bounds():
    file = "/data/local/tmp/dars-review-layout.xml"
    adb("shell", "uiautomator", "dump", file)
    xml = ET.fromstring(adb("exec-out", "cat", file))
    views = []
    classes = {}
    for node in xml.iter("node"):
        if node.get("package") != PACKAGE:
            continue
        key = node.get("class", "")
        classes[key] = classes.get(key, 0) + 1
        match = re.fullmatch(BOUNDS, node.get("bounds", ""))
        if not match:
            continue
        rect = list(map(int, match.groups()))
        if node.get("class") == "android.webkit.WebView":
            views.append(rect)
    if not views:
        OBSERVED["accessibility_classes"] = classes
        raise ValueError("Expected the installed DARS WebView in the Android accessibility tree")
    return max(views, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))


def native_webview_tree(dump):
    # View.toString() gives child bounds in parent coordinates. Only the actual
    # Android view hierarchy can distinguish the native surface from virtual
    # accessibility nodes exposed by Chromium at the display's CSS pixel ratio.
    hierarchy = False
    parents = []
    nodes = []
    for line in dump.splitlines():
        if line.strip() == "View Hierarchy:":
            hierarchy = True
            parents = []
            continue
        if not hierarchy:
            continue
        if line.lstrip().startswith("DecorView@"):
            # Some Android releases print the full-screen decor root without
            # coordinates. Its client-space origin is (0, 0).
            parents = []
            continue
        match = re.match(r"^(\s*)([\w.$]+)\{[^}]*?\s(-?\d+),(-?\d+)-(-?\d+),(-?\d+)\b", line)
        if not match:
            hierarchy = False
            continue
        indent, name = len(match[1]), match[2]
        while parents and parents[-1][0] >= indent:
            parents.pop()
        x, y = parents[-1][1:] if parents else (0, 0)
        left, top, right, bottom = map(int, match.groups()[2:])
        parents.append((indent, x + left, y + top))
        if name in (PACKAGE + ".RustWebView", "android.webkit.WebView"):
            nodes.append({"class": name, "bounds": [x + left, y + top, x + right, y + bottom]})
    return nodes


def native_webview(accessible, scale):
    # The 'top' command asks the app's UI thread for the view hierarchy.
    dump = adb("shell", "dumpsys", "activity", "top").decode(errors="replace")
    sections = re.split(r"(?m)^\s*ACTIVITY\s+", dump)
    nodes = [node for section in sections if section.startswith(PACKAGE + "/")
             for node in native_webview_tree(section)]
    OBSERVED["native_webview_candidates"] = nodes
    close = [node for node in nodes if all(abs(a - b) <= scale
             for a, b in zip(node["bounds"], accessible))]
    if len(close) != 1:
        raise ValueError(f"Expected the native WebView matching accessibility bounds {accessible}: {nodes}")
    return close[0]["bounds"]


def luminance(rgb):
    values = [c / 255 for c in rgb]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in values]
    return sum(v * weight for v, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def icon_contrast(image, bounds):
    pixels = image.crop(tuple(bounds)).convert("RGB")
    counts = pixels.getcolors(pixels.width * pixels.height)
    _, background = max(counts)
    light = [(n, color) for n, color in counts if min(color) >= 175]
    if not light or sum(n for n, _ in light) < 20:
        raise ValueError("The system bar has no detectable light glyphs")
    _, foreground = max(light)
    ratio = (luminance(foreground) + 0.05) / (luminance(background) + 0.05)
    if ratio < 4.5:
        raise ValueError(f"Insufficient system glyph contrast: {ratio:.2f}")
    return {"background_rgb": background, "foreground_rgb": foreground,
            "contrast_ratio": round(ratio, 2), "light_pixels": sum(n for n, _ in light)}


def keyboard(shown):
    end = time.monotonic() + 20
    while time.monotonic() < end:
        bars = rectangles()
        if ("ime" in bars) == shown:
            return bars
        time.sleep(0.5)
    raise TimeoutError(f"Android keyboard did not reach visible={shown}")


def verify(output):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("ANDROID_SERIAL") != "emulator-5554":
        raise RuntimeError("Insets are checked only on the disposable Android emulator")
    previous = adb("shell", "settings", "get", "secure", "show_ime_with_hard_keyboard").decode().strip()
    try:
        OBSERVED["stage"] = "baseline without IME"
        adb("shell", "settings", "put", "secure", "show_ime_with_hard_keyboard", "1")
        if "ime" in rectangles():
            adb("shell", "input", "keyevent", "KEYCODE_BACK")
        bars = keyboard(False)
        field = json.loads((output / "android-webview.json").read_bytes())["viewport_css"]
        scale = field["pixel_ratio"]
        accessible = webview_bounds()
        baseline = native_webview(accessible, scale)
        OBSERVED.update(baseline=baseline, input_and_viewport_css=field, baseline_bars=bars)
        if baseline[1] < bars["statusBars"][3] or baseline[3] > bars["navigationBars"][1]:
            raise ValueError(f"WebView overlaps a system bar: webview={baseline}, bars={bars}")
        image_bytes = adb("exec-out", "screencap", "-p")
        image = Image.open(io.BytesIO(image_bytes))
        metrics = {kind: icon_contrast(image, bars[kind]) for kind in ("statusBars", "navigationBars")}
        (output / "android-system-bars.png").write_bytes(image_bytes)

        OBSERVED["stage"] = "soft keyboard shown"
        # Cross-check the live DOM's CSS viewport with the native surface.
        if abs((baseline[2] - baseline[0]) - field["width"] * scale) > scale or abs(
                (baseline[3] - baseline[1]) - field["height"] * scale) > scale:
            raise ValueError("System WebView bounds and the live document viewport disagree")
        x = round(baseline[0] + field["tap_x_css"] * scale)
        y = round(baseline[1] + field["tap_y_css"] * scale)
        adb("shell", "input", "tap", str(x), str(y))
        with_ime = keyboard(True)
        accessible_keyboard = webview_bounds()
        narrowed = native_webview(accessible_keyboard, scale)
        with_ime = keyboard(True)
        OBSERVED.update(keyboard_bars=with_ime, keyboard_webview=narrowed,
                        keyboard_accessibility_bounds=accessible_keyboard)
        if not (narrowed[1] >= bars["statusBars"][3] and narrowed[3] <= with_ime["ime"][1] < baseline[3]):
            raise ValueError(f"WebView did not clear the IME: webview={narrowed}, ime={with_ime['ime']}")
        (output / "android-keyboard.png").write_bytes(adb("exec-out", "screencap", "-p"))
        OBSERVED["stage"] = "soft keyboard dismissed"
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        keyboard(False)
        accessible_restored = webview_bounds()
        restored = native_webview(accessible_restored, scale)
        if restored != baseline:
            raise ValueError(f"WebView bounds did not recover after keyboard dismissal: {restored}, {baseline}")
        report = {"display_pixels": image.size, "system_bars": bars, "webview": baseline, "bar_pixels": metrics,
                  "keyboard": with_ime["ime"], "webview_with_keyboard": narrowed, "restored_webview": restored,
                  "geometry_source": "Android activity native view hierarchy in physical pixels",
                  "accessibility_webviews": {"baseline": accessible, "keyboard": accessible_keyboard,
                                            "restored": accessible_restored}}
        (output / "android-insets.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    except Exception:
        (output / "android-insets-diagnostic.json").write_text(json.dumps(OBSERVED, indent=2) + "\n", encoding="utf8")
        (output / "android-insets-failure.png").write_bytes(adb("exec-out", "screencap", "-p"))
        raise
    finally:
        if previous == "null":
            adb("shell", "settings", "delete", "secure", "show_ime_with_hard_keyboard")
        else:
            adb("shell", "settings", "put", "secure", "show_ime_with_hard_keyboard", previous)
        adb("shell", "rm", "-f", "/data/local/tmp/dars-review-layout.xml")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
