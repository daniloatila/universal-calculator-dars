"""Exercise the OS-supplied Safari with Apple's WebDriver on a disposable macOS runner."""
import base64
import contextlib
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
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
                       check=True, capture_output=True, timeout=15)
    except (subprocess.SubprocessError, OSError) as err:
        facts.update(status="unavailable", reason=f"Apple driver enablement: {type(err).__name__}")
        return facts
    handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT / "apps/web/dist")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as web:
        threading.Thread(target=web.serve_forever, daemon=True).start()
        with socket.socket() as port:
            port.bind(("127.0.0.1", 0))
            number = port.getsockname()[1]
        api = f"http://127.0.0.1:{number}"
        proc = subprocess.Popen(["/usr/bin/safaridriver", "-p", str(number)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        session = None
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
            request(path + "/url", "POST", {"url": f"http://127.0.0.1:{web.server_port}/"})
            find = lambda css: request(path + "/element", "POST", {"using": "css selector", "value": css})[ELEMENT]
            field = eventual(lambda: find('input[name="expression"]'), 40)
            request(f"{path}/element/{field}/clear", "POST", {})
            request(f"{path}/element/{field}/value", "POST", {"text": "6*7\ue007"})
            result = eventual(lambda: find('[data-testid="result"]'), 20)
            eventual(lambda: re.search(r"\b42\b", request(f"{path}/element/{result}/text")), 20)
            (output / f"safari-{family}.png").write_bytes(base64.b64decode(request(path + "/screenshot"), validate=True))
            facts.update(status="passed", checks=["open-local-production-app", "calculate-6-times-7",
                                                  "observe-result-42", "capture-screenshot"])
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
