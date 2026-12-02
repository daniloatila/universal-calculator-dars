"""Exercise the installed calculator through X11 input and read its actual result pixels."""
import csv
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


def execute(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, timeout=20, **kwargs)


def screen_words(image):
    result = execute("tesseract", image, "stdout", "-l", "eng", "--psm", "11", "tsv",
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    words = {}
    for item in csv.DictReader(io.StringIO(result.stdout), delimiter="\t", quoting=csv.QUOTE_NONE):
        if item.get("level") == "5" and item.get("text"):
            word = item["text"].strip().casefold()
            words.setdefault(word, (int(item["left"]), int(item["top"]), int(item["width"]), int(item["height"])))
    return words


def capture(window, output, root=False):
    if root:
        geom = execute("xdotool", "getwindowgeometry", "--shell", window, capture_output=True, text=True).stdout
        values = dict(line.split("=", 1) for line in geom.splitlines() if "=" in line)
        crop = f"{int(values['WIDTH'])}x{int(values['HEIGHT'])}{int(values['X']):+d}{int(values['Y']):+d}"
        execute("import", "-window", "root", "-crop", crop, "+repage", output)
    else:
        execute("import", "-window", window, output)


def rendered_result(image, words):
    left, top, _, height = words["result"]
    right = words["history"][0] - 35
    bottom = words["expression"][1] - 12
    top += height
    if right <= left or bottom <= top:
        return False
    crop = f"{right-left}x{bottom-top}+{left}+{top}"
    pixels = execute("convert", image, "-crop", crop, "+repage", "-colorspace", "Gray", "-negate",
                     "-resize", "200%", "png:-", stdout=subprocess.PIPE).stdout
    text = execute("tesseract", "stdin", "stdout", "-l", "eng", "--psm", "11",
                   "-c", "tessedit_char_whitelist=0123456789", input=pixels,
                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    return bool(re.search(rb"(?<!\d)42(?!\d)", text))


def verify(executable, output):
    child = subprocess.Popen([str(executable)])
    try:
        window = None
        deadline = time.monotonic() + 90
        with tempfile.TemporaryDirectory() as tmp:
            current = Path(tmp) / "window.png"
            method = "window"
            words = {}
            while time.monotonic() < deadline:
                if child.poll() is not None:
                    raise RuntimeError("Calculator exited before the rendered result test")
                if not window:
                    found = subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "^Universal Calculator \\(DARS\\)$"],
                                           capture_output=True, text=True, timeout=5)
                    if found.returncode == 0:
                        window = found.stdout.splitlines()[0]
                if window:
                    for method in ("window", "root-crop"):
                        capture(window, current, root=method == "root-crop")
                        words = screen_words(current)
                        if {"expression", "result", "history", "standard"}.issubset(words):
                            break
                    else:
                        time.sleep(1)
                        continue
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError("Standard calculator labels were not rendered in the window or on the X11 root")
            x, y, width, height = words["expression"]
            execute("xdotool", "windowfocus", "--sync", window)
            execute("xdotool", "mousemove", "--window", window, x + max(15, width // 2), y + height + 27, "click", "1")
            execute("xdotool", "key", "--clearmodifiers", "ctrl+a")
            execute("xdotool", "type", "--clearmodifiers", "--delay", "100", "6*7")
            execute("xdotool", "key", "--clearmodifiers", "Return")
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                capture(window, current, root=method == "root-crop")
                if rendered_result(current, words):
                    output.write_bytes(current.read_bytes())
                    # A full virtual-display capture independently retains the surrounding screen.
                    execute("import", "-window", "root", output.with_name(output.stem + "-screen.png"))
                    return {"entry": "X11 pointer and keyboard", "expression": "6*7", "result": "42",
                            "readback": "OCR restricted to rendered Result panel", "capture": method}
                time.sleep(0.8)
            raise RuntimeError("DARS did not render 42 in the Result panel after entering 6*7")
    finally:
        if child.poll() is None:
            child.terminate()
        child.wait(timeout=20)


if __name__ == "__main__":
    import os
    if os.environ.get("GITHUB_ACTIONS") != "true":
        sys.exit("Run this review test on a disposable CI virtual display")
    destination = Path(sys.argv[2])
    receipt = verify(Path(sys.argv[1]), destination)
    destination.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")
