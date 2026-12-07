"""Verify SDK tarball contents and consumers without an npm or crates.io publication."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

root=Path(__file__).resolve().parents[2]
artifacts=root/"artifacts/objective-07"
revision=artifacts/"revision-01"
build=artifacts/"sdk"
def digest(data): return hashlib.sha256(data).hexdigest()
def verified_package(path, expected_license, js):
    with tarfile.open(path) as tar:
        names=tar.getnames()
        assert len(names)==len(set(names))
        assert all(not m.issym() and not m.islnk() and not m.name.startswith("/") and ".." not in Path(m.name).parts for m in tar)
        top="package" if js else path.name.removesuffix(".crate")
        assert tar.extractfile(top+"/LICENSE").read()==expected_license
        if js:
            assert all(name.startswith("package/") for name in names)
            assert {top+"/"+n for n in ["index.js","index.d.ts","example.ts","example.html","README.md","README.pt-BR.md"]}<=set(names)
            assert sum(n.endswith(".wasm") for n in names)==22
        elif top.startswith("dars-core-"):
            assert top+"/examples/exact-proof.rs" in names
    return {"file":path.name,"bytes":path.stat().st_size,"sha256":digest(path.read_bytes()),"entries":len(names),"license":"Apache-2.0"}

def main():
    version="0.9.1"
    license_bytes=(root/"LICENSE").read_bytes()
    packages=[verified_package(p,license_bytes,False) for p in [root/"target/package"/(name+"-"+version+".crate") for name in ("dars-core","dars-universal")]]
    packages.append(verified_package(build/("dars-calculator-sdk-"+version+".tgz"),license_bytes,True))
    probe=json.loads((revision/"sdk-chrome.json").read_bytes())
    assert probe["version"]==version and probe["externalRequests"]==0 and probe["loadedWasm"]==3
    assert probe["offlineNpmInstall"] and probe["packageSha256"]==packages[-1]["sha256"]
    assert probe["independentNativeHost"]=={"value":"15/2","updaterCalls":0}
    vite=probe["vite"]
    assert vite["engines"]==22 and vite["emittedAndVerifiedFiles"]>=44 and vite["modifiedEngineRejected"]
    for mode in ("development","production"):
        assert vite[mode]["result"]==probe["exact"] and vite[mode]["externalRequests"]==0 and vite[mode]["wasm"]==1
    example=json.loads((revision/"rust-example.json").read_bytes())
    assert example["proof"]["result"]==probe["exact"]
    browser= {"packages":packages,"browser":probe,"rust_example_result":example["proof"]["result"],"published_to_registry":False}
    cli=json.loads(subprocess.check_output([sys.executable,"-B",str(root/"tests/verify-distribution-cli.py"),sys.argv[1]]))
    for section,data in [("cli",cli),("sdk",browser)]:
        target=root/f"evidence/objective-07/revision-01/{section}/verification.json"
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8",newline="\n")
    print("Verified package payloads, SDK example, browser receipt and CLI exchange.")
if __name__=="__main__": main()
