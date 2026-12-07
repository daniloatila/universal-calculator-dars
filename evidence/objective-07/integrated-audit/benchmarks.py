"""Index timings with their binary/host and keep memory definitions separate."""
import hashlib
import json
from pathlib import Path

EVIDENCE=Path(__file__).resolve().parents[1]
ROOT=EVIDENCE.parents[1]
def read(p): return json.loads(p.read_bytes())
def local(p): return read(EVIDENCE/p)
wasm=read(ROOT/"artifacts/objective-07/native-wasm-latency.json")
web=local("web-pwa/published-artifact-chrome.json")
demo=local("web-pwa/public-demo.json")
updater=local("updater/physical-upgrade.json")
physical=local("windows/physical-benchmark.json")
manifest=local("artifact-manifest.json")
assert web["worker_sha256"]==demo["service_worker_sha256"] and web["current_cold"]["wasm"]==1
binary=EVIDENCE/"windows/hosted-executable.json"
exe=read(binary)
assert physical["candidate"]["sha256"]==exe["exe_sha256"]
assert wasm["webAssembly"]["iterations"]==2400
loader=ROOT/"apps/web/src/wasm/dars_wasm_bg.wasm"
digest=hashlib.sha256(loader.read_bytes()).hexdigest()
assert loader.stat().st_size==wasm["size"]["wasmBytes"]
assert digest in local("updater/physical-provenance.json")["source_verification"]["packed_wasm"].values()
out={"schema":1,"source":exe["commit"],"physical_windows":physical,"physical_data":"windows/physical-benchmark.json",
     "math_latency":{"method":"2400 warm calls from Node into the local Rust/WASM Standard evaluator with six expressions, including result serialization.",
                     "runner":"benchmarks/baseline.mjs","engine_sha256":digest,"samples":wasm["webAssembly"],"environment":wasm["environment"]},
     "earlier_physical_pairs":["windows/run-46948675318/physical-benchmark.json","windows/run-46953742937/physical-benchmark.json"],
     "public_web":{"worker_sha256":web["worker_sha256"],"browser":web["version"],"cold":web["current_cold"],
                   "gzip_method":"gzip each unique requested resource, without HTTP headers","evidence":"web-pwa/published-artifact-chrome.json"},
     "local_authenticated_update":{"method":updater["loopback_benchmark_profile"],"signed_check_ms":updater["loopback_signed_check_ms"],
                                   "payload":"isolated NSIS update","system_network_changed":False,"network":"loopback; external release fetch not timed"},
     "available_installer_sizes":[{"target":x["platform"],"source":x["source"],"name":f["name"],"bytes":f["bytes"]} for x in manifest["native_candidate_artifacts"] for f in x["packages"]],
     "windows_bundled_webview_runtime_bytes":0,
     "long_term_webview_retention":"open","basic_physical_increment_below_100_MB":"unproven; system-wide in-use deltas include other processes and do not isolate DARS",
     "limits":"New WebView profiles on the same physical device. Idle CPU, private commit, private resident memory, shared-page estimates and working-set readings are separate counters."}
(EVIDENCE/"benchmarks.json").write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
