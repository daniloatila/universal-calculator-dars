"""Generate sanitized dependency and policy evidence from a fresh audit."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import tomllib
from datetime import datetime, timezone
import shutil

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence/objective-08/security-audit"


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, encoding="utf8")


def write(name, data):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / name).write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf8", newline="\n")


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--web-fix", action="store_true")
    mode.add_argument("--verification", action="store_true")
    args = parser.parse_args()
    source = run("git", "rev-parse", "HEAD").strip()
    report_name = "verification.json" if args.verification else "web-fix.json" if args.web_fix else "audit.json"
    expected = {"verification.json": "d2999567a21e89eff7187e3b9f6bdd3fe1d17328",
                "web-fix.json": "a2722b8a5c0390441436f0a4c7748c14be114ad3",
                "audit.json": "11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8"}
    if source != expected[report_name]:
        parser.error(f"Use a disposable checkout of {expected[report_name]} for {report_name}")
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    scopes = ("apps/web", "scripts/distribution")
    manifests = ["Cargo.lock", *[f"{d}/package-lock.json" for d in scopes]]
    run("git", "diff", "--exit-code", source, "--", *manifests, ".github/workflows")
    audit = json.loads(run("cargo", "audit", "--deny", "yanked", "--json"))
    assert audit["database"]["last-commit"] and audit["vulnerabilities"]["count"] == 0
    notices = [{"id": entry["advisory"]["id"], "kind": kind, "crate": entry["package"]["name"],
                "version": entry["package"]["version"], "title": entry["advisory"]["title"]}
               for kind, rows in audit.get("warnings", {}).items() for entry in rows]
    metadata = json.loads(run("cargo", "metadata", "--locked", "--offline", "--format-version", "1"))
    packages = metadata["packages"]
    nodes = metadata["resolve"]["nodes"]
    selected = {node["id"] for node in nodes}
    versions = {p["id"]:p["name"]+"@"+p["version"] for p in packages}
    # Only inspect the actual source directories in the locked resolver graph.
    api = re.compile(rb"\b(?:VariantStrIter|array_iter_str)\b")
    hits = {}
    examined = 0
    for package in packages:
        if package["id"] not in selected:
            continue
        name = versions[package["id"]]
        directory = Path(package["manifest_path"]).parent
        for f in (directory/"src").rglob("*.rs"):
            examined += 1
            if api.search(f.read_bytes()):
                hits.setdefault(name, []).append(f.relative_to(directory).as_posix())
    for note in notices:
        key = note["crate"]+"@"+note["version"]
        ids = {i for i in selected if versions[i] == key}
        parents = [versions[n["id"]] for n in nodes if ids.intersection(n["dependencies"])]
        note.update(selected_by_metadata=bool(ids), direct_parents=sorted(parents))
    lock = tomllib.loads((ROOT/"Cargo.lock").read_text(encoding="utf8"))
    owners = [p["name"] for p in lock["package"] if any(d.split()[0]=="chrono" for d in p.get("dependencies", []))]
    tree = run("cargo","tree","--workspace","--locked","--offline","--target","all" ,"--prefix","none")
    for note in notices:
        note["shown_in_all_target_tree"] = bool(re.search("(?m)^"+re.escape(note["crate"]+" v"+note["version"])+r"(?: |$)",tree))
    js = {folder:json.loads(run(npm, "audit", "--prefix", folder, "--json"))["metadata"] for folder in scopes}
    assert all(r["vulnerabilities"]["total"] == 0 for r in js.values())
    run("actionlint")
    workflows = [*ROOT.glob(".github/workflows/*.yml"), *ROOT.glob(".github/actions/*/action.yml")]
    actions = sorted({v for path in workflows for v in re.findall(r"(?m)^\s*(?:- )?uses:\s+([^\s#]+)",path.read_text(encoding="utf8"))})
    assert all(re.fullmatch(r"[a-zA-Z0-9_.\-/]+@[a-f0-9]{40}",a) or a.startswith("./.github/") for a in actions)
    conf = json.loads((ROOT/"apps/desktop/tauri.conf.json").read_bytes())["app"]
    assert not conf["withGlobalTauri"] and conf["security"]["capabilities"] == []
    assert "connect-src 'self'" in conf["security"]["csp"]
    trust = json.loads((ROOT/"apps/desktop/src/updater/trust.json").read_bytes())
    assert trust == {"stable":None,"experimental":None}
    write(report_name, dict(source=source, utc=datetime.now(timezone.utc).isoformat(),
        checksums={n:hashlib.sha256(run("git","show",source+":"+n).encode("utf8")).hexdigest() for n in manifests},
        rustsec=audit["database"], cargo_audit=run("cargo","audit","--version").strip(), deny_yanked=True,
        npm=js, vulnerabilities=audit["vulnerabilities"], notices=notices,
        chrono_in_lockfile=owners, glib_references=hits, rust_files=examined,
        inspection="Literal API names in src/**/*.rs of cargo metadata packages. Includes test-only references, excludes generated code, macros expanded at build and FFI outside those trees. No dynamic reachability claim.",
        actionlint=run("actionlint","-version").splitlines()[0], actions=actions, policy=conf["security"], trust=trust))


if __name__ == "__main__":
    main()
