"""Exercise the OS-supplied Safari with Apple's WebDriver on a disposable macOS runner."""
import base64
import contextlib
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
ELEMENT = "element-6066-11e4-a52e-4f735466cecf"


def request(address, method="GET", payload=None, timeout=35):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(address, data=data, method=method, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=timeout) as reply:
        return json.load(reply)["value"]


def eventual(operation, timeout):
    deadline = time.monotonic() + timeout
    while True:
        try:
            value = operation()
            if value:
                return value
        except (HTTPError, URLError):
            pass
        if time.monotonic() >= deadline:
            raise TimeoutError("Safari WebDriver condition timed out")
        time.sleep(0.5)


def check(output, family="macOS", udid=None):
    if os.environ.get("GITHUB_ACTIONS") != "true" or sys.platform != "darwin":
        raise RuntimeError("Safari review is restricted to hosted macOS")
    facts = {"browser": "Safari", "environment": family}
    if udid:
        facts["kind"] = "simulator"
    try:
        subprocess.run(["sudo", "-n", "/usr/bin/safaridriver", "--enable"],
                       check=True, capture_output=True, timeout=60)
    except (subprocess.SubprocessError, OSError) as err:
        # An already-enabled driver can still create a session after this preliminary command times out.
        facts["enablement_warning"] = type(err).__name__
    handler = functools.partial(SimpleHTTPRequestHandler, directory=os.environ.get("DARS_SAFARI_DIST", ROOT / "apps/web/dist"))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as web:
        threading.Thread(target=web.serve_forever, daemon=True).start()
        with socket.socket() as port:
            port.bind(("127.0.0.1", 0))
            number = port.getsockname()[1]
        api = f"http://127.0.0.1:{number}"
        proc = subprocess.Popen(["/usr/bin/safaridriver", "-p", str(number)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        session = None
        stage = "create-session"
        try:
            caps = {"browserName": "safari", "platformName": "iOS" if udid else "macOS"}
            if udid:
                caps.update({"safari:useSimulator": True, "safari:deviceUDID": udid})
            try:
                eventual(lambda: request(api + "/status"), 10)
                session = request(api + "/session", "POST", {"capabilities": {"alwaysMatch": caps}},
                                  timeout=100 if udid else 35)
            except (HTTPError, URLError, TimeoutError) as err:
                reason = type(err).__name__
                if isinstance(err, HTTPError):
                    body = err.read()
                    try:
                        reason = json.loads(body)["value"]["error"]
                    except (KeyError, TypeError, ValueError):
                        reason = f"HTTP {err.code}"
                facts.update(status="unavailable", reason="Apple driver could not create session: " + reason)
                return facts
            path = api + "/session/" + session["sessionId"]
            facts["version"] = session["capabilities"].get("browserVersion")
            stage = "open-local-production-app"
            request(path + "/url", "POST", {"url": f"http://127.0.0.1:{web.server_port}/"})
            find = lambda css: request(path + "/element", "POST", {"using": "css selector", "value": css})[ELEMENT]
            def read_value(css, prop):
                return request(f"{path}/element/{find(css)}/{prop}")
            def script(source, *args):
                return request(path + "/execute/sync", "POST", {"script": source, "args": list(args)})
            def visible_button(css):
                button = {ELEMENT: eventual(lambda: find(css), 35)}
                script("arguments[0].scrollIntoView({block:'center',inline:'center',behavior:'instant'})", button)
                eventual(lambda: script("""
                    const button = arguments[0], rect = button.getBoundingClientRect();
                    const hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2);
                    return !button.disabled && button.contains(hit);
                """, button), 12)
                return button
            expression = 'input[name="expression"]'
            result = '[data-testid="result"]'
            stage = "wait-for-expression"
            eventual(lambda: find(expression), 45)
            facts["input_method"] = "visible-keypad-dom-activation" if udid else "visible-calculator-keypad"
            facts["keypad_readback"] = []
            keys = (("6", "6"), ("Multiply", "6*"), ("7", "6*7"), ("Calculate", None))
            def selector(label, expected):
                return f'.keypad button[aria-label="{label}"]' if expected else '.keypad button.key-equals:not(:disabled)'
            for label, expected in keys:
                stage = "click-" + label
                css = selector(label, expected)
                if udid:
                    # Exercise the public button handler and actual Rust result, independently of driver touch delivery.
                    script("arguments[0].click()", visible_button(css))
                else:
                    button = eventual(lambda: find(css), 35)
                    request(f"{path}/element/{button}/click", "POST", {})
                if expected:
                    stage = "read-input-after-" + label
                    eventual(lambda: read_value(expression, "property/value") == expected, 12)
                    facts["keypad_readback"].append(expected)
            stage = "read-rendered-and-canonical-result"
            eventual(lambda: read_value(result, "text").strip() == "42"
                     and read_value(result, "attribute/data-canonical") == "42", 35)
            facts["rendered_result"] = facts["canonical_result"] = "42"
            stage = "capture-screenshot"
            if udid:
                script("arguments[0].scrollIntoView({block:'center',behavior:'instant'})", {ELEMENT: find(result)})
            (output / f"safari-{family}.png").write_bytes(base64.b64decode(request(path + "/screenshot"), validate=True))
            facts.update(status="passed", checks=["open-local-production-app", "calculate-6-times-7",
                                                  "observe-result-42", "capture-screenshot"])
            if udid:
                touch = {"method": "webdriver-single-finger-tap", "keypad_readback": []}
                facts["touch"] = touch
                try:
                    script("arguments[0].click()", visible_button('.keypad button.key-clear'))
                    eventual(lambda: read_value(expression, "property/value") == "", 12)
                    for label, expected in keys:
                        touch["stage"] = "tap-" + label
                        button = visible_button(selector(label, expected))
                        script("""
                          window.darsReviewTrustedClick = false;
                          arguments[0].addEventListener('click', event => {
                            window.darsReviewTrustedClick = event.isTrusted;
                          }, {once:true});
                        """, button)
                        request(path + "/actions", "POST", {"actions": [{
                            "type": "pointer", "id": "finger", "parameters": {"pointerType": "touch"},
                            "actions": [{"type": "pointerMove", "duration": 0, "x": 0, "y": 0, "origin": button},
                                        {"type": "pointerDown", "button": 0}, {"type": "pause", "duration": 50},
                                        {"type": "pointerUp", "button": 0}]}]})
                        eventual(lambda: script("return window.darsReviewTrustedClick === true"), 10)
                        if expected:
                            eventual(lambda: read_value(expression, "property/value") == expected, 12)
                            touch["keypad_readback"].append(expected)
                    eventual(lambda: read_value(result, "text").strip() == "42"
                             and read_value(result, "attribute/data-canonical") == "42", 35)
                    touch.update(status="passed", rendered_result="42", canonical_result="42")
                except (HTTPError, URLError, TimeoutError, ValueError) as err:
                    touch.update(status="unconfirmed", reason=type(err).__name__)
            return facts
        except (HTTPError, URLError, TimeoutError, ValueError) as err:
            facts.update(status="failed", stage=stage, reason=type(err).__name__)
            with contextlib.suppress(Exception):
                facts["observed_input"] = read_value(expression, "property/value")[:40]
                facts["observed_result"] = read_value(result, "text")[:40]
                facts["observed_canonical"] = read_value(result, "attribute/data-canonical")
            with contextlib.suppress(Exception):
                (output / f"safari-{family}.png").write_bytes(base64.b64decode(request(path + "/screenshot"), validate=True))
            return facts
        finally:
            if session:
                with contextlib.suppress(Exception):
                    request(api + "/session/" + session["sessionId"], "DELETE")
            proc.terminate()
            proc.wait(timeout=10)
            web.shutdown()


if __name__ == "__main__":
    output = Path(sys.argv[1])
    label = sys.argv[2] if len(sys.argv) > 2 else "macOS"
    receipt = check(output, label, sys.argv[3] if len(sys.argv) > 3 else None)
    (output / f"safari-{label}.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")
    if receipt["status"] == "failed":
        sys.exit(1)
