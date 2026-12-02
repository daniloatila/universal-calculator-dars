"""Emit the all-target Rust and npm candidate build inventory (CycloneDX 1.6)."""
import argparse
import base64
import json
from pathlib import Path
import subprocess
import tomllib
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]

def generate():
    components, edges = {}, {}
    def component(ref, name, version, license_name, digest=None):
        item = {"type":"library","bom-ref":ref,"name":name,"version":version}
        if license_name:
            item["licenses"] = [{"license":{"name":license_name}}]
        if digest:
            item["hashes"] = [{"alg":digest[0],"content":digest[1]}]
        if ref in components:
            assert components[ref] == item, ref
        components[ref] = item
        edges.setdefault(ref,set())

    cargo = json.loads(subprocess.check_output(["cargo","metadata","--locked","--format-version","1"],cwd=ROOT))
    checks = {(p["name"],p["version"]):p.get("checksum") for p in tomllib.loads((ROOT/"Cargo.lock").read_text())["package"]}
    refs = {}
    for package in cargo["packages"]:
        n,v = package["name"], package["version"]
        ref = "pkg:cargo/"+n+"@"+v
        refs[package["id"]] = ref
        checksum = checks[n,v]
        component(ref,n,v,package["license"],("SHA-256",checksum) if checksum else None)
    for node in cargo["resolve"]["nodes"]:
        edges[refs[node["id"]]].update(refs[x["pkg"]] for x in node["deps"])
    roots = {refs[i] for i in cargo["workspace_members"]}
    for location in ["apps/web","scripts/distribution"]:
        lock = json.loads((ROOT/location/"package-lock.json").read_bytes())
        packages = lock["packages"]
        ids = {}
        for path, info in packages.items():
            name = info.get("name") or path.split("node_modules/")[-1]
            ref = "pkg:npm/"+quote(name,safe="/")+"@"+info["version"]
            ids[path] = ref
            digest = None
            if "integrity" in info:
                algorithm,encoded=info["integrity"].split("-",1)
                digest=({"sha512":"SHA-512","sha256":"SHA-256","sha1":"SHA-1"}[algorithm],base64.b64decode(encoded,validate=True).hex())
            component(ref,name,info["version"],info.get("license"),digest)
        roots.add(ids[""])
        for path, info in packages.items():
            wanted = set(info.get("dependencies",{})) | set(info.get("optionalDependencies",{})) | set(info.get("peerDependencies",{}))
            if not path: wanted.update(info.get("devDependencies",{}))
            for dep in wanted:
                # Node resolves from the package and then each enclosing node_modules directory.
                levels = path.split("/node_modules/") if path else []
                while True:
                    candidate = "/".join(filter(None,["/node_modules/".join(levels),"node_modules",dep]))
                    if candidate in ids:
                        edges[ids[path]].add(ids[candidate])
                        break
                    if not levels:
                        optional_peer = info.get("peerDependenciesMeta",{}).get(dep,{}).get("optional")
                        if not optional_peer and dep not in info.get("optionalDependencies",{}):
                            raise ValueError(f"Required dependency {dep} missing for {path}")
                        break
                    levels.pop()
    app = "dars-distribution-candidate"
    edges[app] = roots
    return {"bomFormat":"CycloneDX","specVersion":"1.6","version":1,
        "metadata":{"component":{"type":"application","bom-ref":app,"name":"DARS","version":"0.9.0"}},
        "components":[components[k] for k in sorted(components)],
        "dependencies":[{"ref":k,"dependsOn":sorted(edges[k])} for k in sorted(edges)]}

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    inventory=generate()
    result=json.dumps(inventory,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n"
    if args.check:
        if args.output.read_text(encoding="utf8")!=result: raise SystemExit("Inventory differs from locked dependency graph")
    else:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(result,encoding="utf8",newline="\n")
    print(f"Verified {len(inventory['components'])} components and {sum(len(d['dependsOn']) for d in inventory['dependencies'])} dependency edges.")
