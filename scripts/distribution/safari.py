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


def request(address, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(address, data=data, method=method, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=35) as reply:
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
                session = request(api + "/session", "POST", {"capabilities": {"alwaysMatch": caps}})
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
            expression = 'input[name="expression"]'
            result = '[data-testid="result"]'
            stage = "wait-for-expression"
            eventual(lambda: find(expression), 45)
            facts["input_method"] = "visible-calculator-keypad"
            facts["keypad_readback"] = []
            for label, expected in (("6", "6"), ("Multiply", "6*"), ("7", "6*7"), ("Calculate", None)):
                stage = "click-" + label
                css = f'.keypad button[aria-label="{label}"]' if expected else '.keypad button.key-equals:not(:disabled)'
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
            (output / f"safari-{family}.png").write_bytes(base64.b64decode(request(path + "/screenshot"), validate=True))
            facts.update(status="passed", checks=["open-local-production-app", "calculate-6-times-7",
                                                  "observe-result-42", "capture-screenshot"])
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
