"""Describe the packed browser SDK and verify the embedded runtime file inventory."""
import hashlib
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parents[3]
EVIDENCE=ROOT/"evidence/objective-07"
def digest(data):
    return hashlib.sha256(data).hexdigest()
def hashes(h):
    return [{"alg":"SHA-256","content":h}]
receipt=json.loads((EVIDENCE/"sdk/verification.json").read_bytes())
package=next(p for p in receipt["packages"] if p["file"].endswith(".tgz"))
archive=ROOT/"artifacts/objective-07/sdk"/package["file"]
assert package["sha256"]==digest(archive.read_bytes())==receipt["browser"]["packageSha256"]
with tarfile.open(archive) as t:
    metadata=json.load(t.extractfile("package/package.json"))
    runtime=json.load(t.extractfile("package/runtime-assets.json"))
    files=[]
    for record in runtime["files"]:
        payload=t.extractfile("package/"+record["path"]).read()
        assert len(payload)==record["size"] and digest(payload)==record["sha256"]
        files.append({"type":"file","bom-ref":"sdk-file:"+record["path"],"name":record["path"],"hashes":hashes(record["sha256"])})
assert len(files)==45 and sum(f["name"].endswith(".wasm") for f in files)==22
root="pkg:npm/%40dars-calculator/sdk@"+metadata["version"]
locked=json.loads((EVIDENCE/"sbom/components.cdx.json").read_bytes())
glue=[c for c in locked["components"] if c["name"] in {"dars-wasm","dars-tool-wasm"}]
assert len(glue)==2
bom={"bomFormat":"CycloneDX","specVersion":"1.6","version":1,
     "metadata":{"component":{"type":"library","name":metadata["name"],"version":metadata["version"],"bom-ref":root,"purl":root,
                 "licenses":[{"license":{"id":metadata["license"]}}],"hashes":hashes(package["sha256"])}},
     "components":glue+files,"dependencies":[{"ref":root,"dependsOn":[c["bom-ref"] for c in glue+files]}]}
(EVIDENCE/"sbom/sdk.cdx.json").write_text(json.dumps(bom,indent=2)+"\n",encoding="utf8",newline="\n")
