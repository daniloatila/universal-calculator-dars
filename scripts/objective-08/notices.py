"""Build a conservative DARS 1.0.0 notice index offline from verified archives.

Run with the pinned Windows toolchain, populated Cargo and npm caches, installed
Windows web/distribution tools and the local production build. No package is
installed, no project dependency is executed, no archive member is extracted.
"""
from __future__ import annotations

import argparse
import base64
from collections import Counter
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tomllib

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "evidence/objective-08/security-audit"
NOTICES = AUDIT / "notices"
SBOM = AUDIT / "components.cdx.json"
SOURCE = "11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8"
WEB_SOURCE = "a2722b8a5c0390441436f0a4c7748c14be114ad3"
MANIFESTS = ("apps/web", "scripts/distribution")
PUBLIC = re.compile(r"^(?:licen[sc]e|copying|unlicense|copyright|notice|patents|third-party-license|authors)(?:$|[._-]|s[.])", re.I)
EXTRA = {"openssl/LICENSE.txt", "openssl/external/perl/Text-Template-1.56/LICENSE",
         "src/spin/LICENSE", "src/unicode_tables/LICENSE-UNICODE"}
JS = {"react", "react-dom", "scheduler", "vite"}
MAC = ("x86_64-apple-darwin", "aarch64-apple-darwin")
NATIVE = ("x86_64-pc-windows-msvc", "aarch64-pc-windows-msvc",
          "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", *MAC,
          "aarch64-linux-android", "x86_64-linux-android", "aarch64-apple-ios")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dumped(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, encoding="utf8")


def normalize(text):
    return "\n".join(line.rstrip() for line in text.splitlines()).strip() + "\n"


def cargo_scope():
    # Conservative normal dependency graphs, before optimization and dead stripping.
    plans = {
        **{t: (t, "-p", "dars-desktop", "--features", "custom-protocol") for t in NATIVE},
        "cli-win64": ("x86_64-pc-windows-msvc", "-p", "dars-cli"),
        "sdk-win64": ("x86_64-pc-windows-msvc", "-p", "dars-core", "-p", "dars-universal"),
        "browser": ("wasm32-unknown-unknown", "-p", "dars-wasm", "-p", "dars-tool-wasm", "--all-features")
    }
    scope = {}
    for label, (target, *options) in plans.items():
        text = command("cargo", "tree", "--locked", "--offline", "--prefix", "none",
                       "--format", "{p}", "--edges", "normal,no-proc-macro",
                       "--target", target, *options)
        for match in re.finditer(r"^([-\w]+) v(\S+)", text, re.M):
            scope.setdefault(match.groups(), set()).add(label)
    return {key: sorted(labels) for key, labels in scope.items()}


def assets():
    """Look for representative runtime markers without treating them as a linker map."""
    web = ROOT / "apps/web"
    files = {p.relative_to(web / "dist").as_posix(): p for p in (web / "dist").rglob("*") if p.is_file()}
    counts = Counter(p.suffix for p in files.values())
    static = {}
    for name in ("dars.svg", "dars-192.png", "dars-512.png", "manifest.webmanifest"):
        body = files[name].read_bytes()
        assert body == (web / "public" / name).read_bytes()
        static[name] = sha(body)
    markers = {"react": "react.transitional.element", "react-dom": "react-dom",
               "scheduler": "unstable_scheduleCallback", "vite": "vite:preloadError"}
    scripts = [p.read_text(encoding="utf8") for p in files.values() if p.suffix == ".js"]
    hits = {owner: sum(token in text for text in scripts) for owner, token in markers.items()}
    assert all(hits.values()) and counts[".wasm"] == 22
    assert not set(counts) & {".ttf", ".otf", ".woff", ".woff2", ".eot"}
    assert not any(re.search(r"@font-face|url\s*\(", p.read_text(encoding="utf8"), re.I)
                   for p in files.values() if p.suffix == ".css")
    return {"file_types": dict(counts), "markers": markers, "js_files_matching": hits,
            "public_files_sha256": static, "css_url_or_font_face": False}


def read_archive(path, component, strip):
    raw = path.read_bytes()
    digest, = component["hashes"]
    algo = digest["alg"].replace("-", "").lower()
    assert hashlib.new(algo, raw).hexdigest() == digest["content"], component["bom-ref"]
    selected = {}
    with tarfile.open(mode="r:gz", fileobj=io.BytesIO(raw)) as archive:
        for item in archive:
            if not item.isfile():
                continue
            assert item.name.startswith(strip + "/")
            key = item.name[len(strip) + 1:]
            if (key in EXTRA or key in ("Cargo.toml", ".cargo_vcs_info.json", "package.json")
                    or "/" not in key and PUBLIC.match(key)):
                assert key not in selected and item.size < 2_000_000
                selected[key] = archive.extractfile(item).read()
    return selected


def collect(npm_cache, check):
    if not __debug__:
        raise RuntimeError("Assertion checks must be enabled")
    scope = ("apps/web/src", "apps/web/public", "apps/web/offline-worker.js", "apps/desktop/src",
             "crates", "Cargo.lock", "Cargo.toml", "apps/web/package-lock.json", "scripts/distribution/package-lock.json")
    changed = command("git", "diff", "--name-only", SOURCE, "--", *scope).splitlines()
    if changed:
        # Only compare with the original inventory when both offline fixes match exactly.
        # Generating an inventory under the package source ID still requires that source.
        if not check or changed != ["apps/web/offline-worker.js", "apps/web/src/offline.ts"]:
            raise ValueError("Expected the package source or the audited web correction in check mode")
        command("git", "diff", "--quiet", WEB_SOURCE, "--", *scope)
    roots = json.loads(SBOM.read_bytes())["components"]
    upstream = json.loads((NOTICES / "upstream.json").read_bytes())
    assert sha((NOTICES / "upstream.json").read_bytes()) == "c1e32ed56574bc786a39597eacb60835c5bb1a68ed527fc7b2b188130133cae4"
    assert len(roots) == 562 and command("rustc", "--version").startswith("rustc 1.100.0 ")
    vcs = upstream["tree"]
    for blob, text in upstream["blobs"].items():
        b = text.encode()
        assert hashlib.sha1(f"blob {len(b)}\0".encode() + b).hexdigest() == blob
    scope = cargo_scope()
    cargo = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo"))
    archives = cargo / "registry/cache"
    records, texts, special = [], {}, {}
    refs = {(row["name"], row["version"]) for row in roots}
    assert not (scope.keys() - refs), scope.keys() - refs

    def add(destination, owner, filename, raw):
        cleaned = normalize(raw.decode("utf-8-sig"))
        digest = sha(cleaned.encode())
        texts.setdefault(digest, {"text": cleaned, "owners": []})["owners"].append(owner)
        destination.append({"file": filename, "input_sha256": sha(raw), "text_sha256": digest})

    registry = {}
    for base in MANIFESTS:
        packages = json.loads((ROOT / base / "package-lock.json").read_bytes())["packages"]
        for name, record in packages.items():
            if not name:
                continue
            key = record.get("name", name.split("node_modules/")[-1]), record["version"]
            registry[key] = (base, name, record)

    for item in roots:
        name, version, ref = item["name"], item["version"], item["bom-ref"]
        key = name, version
        files = []
        row = {"component": ref, "texts": files}
        records.append(row)
        if not item.get("hashes"):
            assert name.startswith("dars-")
            row["scope"] = "project"
            continue
        row["declared"] = item["licenses"][0]["license"]["name"]
        if ref.startswith("pkg:cargo/"):
            package = f"{name}-{version}"
            path, = archives.glob(f"index.crates.io-*/{package}.crate")
            data = read_archive(path, item, package)
            manifest = tomllib.loads(data.pop("Cargo.toml").decode())["package"]
            assert (manifest["name"], manifest["version"]) == key
            row["targets"] = scope.get(key, [])
            row["scope"] = "normal dependency" if row["targets"] else "other locked Rust"
            row["source"] = f"https://static.crates.io/crates/{name}/{package}.crate"
            info = json.loads(data.pop(".cargo_vcs_info.json", b"{}"))
            if not data:
                commit = info.get("git", {}).get("sha1")
                if commit in vcs:
                    bound = vcs[commit]
                    assert manifest["repository"] == "https://github.com/" + bound["repository"]
                    row["supplement"] = manifest["repository"] + "/tree/" + commit
                    data = {k: upstream["blobs"][v].encode() for k, v in bound["files"].items()}
                elif name == "selectors":
                    assert row["declared"] == "MPL-2.0"
                    row["cross_reference"] = "pkg:cargo/cssparser@0.38.0"
                elif name in ("winapi-i686-pc-windows-gnu", "winapi-x86_64-pc-windows-gnu"):
                    assert not row["targets"] and manifest["repository"] == "https://github.com/retep998/winapi-rs"
                    row["cross_reference"] = "pkg:cargo/winapi@0.3.9"
                else:
                    raise ValueError(f"No notice for {ref}")
        else:
            base, local, lock = registry[key]
            row["scope"] = "web runtime or generated helper" if name in JS else "npm tools"
            assert name in JS or lock.get("dev")
            algo, encoded = lock["integrity"].split("-", 1)
            digest = base64.b64decode(encoded).hex()
            path = npm_cache / "_cacache/content-v2" / algo / digest[:2] / digest[2:4] / digest[4:]
            installed = ROOT / base / local
            row["installed"] = installed.is_dir()
            if not row["installed"]:
                assert name not in JS and lock.get("optional")
                row["scope"] = "optional npm, absent"
                continue
            prefix = name[7:] if name.startswith("@types/") else "package"
            data = read_archive(path, item, prefix)
            manifest = json.loads(data.pop("package.json"))
            assert (manifest["name"], manifest["version"]) == key
            for filename, value in data.items():
                assert (installed / filename).read_bytes() == value
            if not data:
                assert name in ("@tauri-apps/cli-win32-x64-msvc", "@rolldown/binding-win32-x64-msvc")
                row["cross_reference"] = ("pkg:npm/%40tauri-apps/cli@" if name.startswith("@tauri") else "pkg:npm/rolldown@") + version
        for filename in sorted(data):
            add(files, ref, filename, data[filename])

    by_ref = {r["component"]: r for r in records}
    for row in records:
        if "cross_reference" in row:
            assert by_ref[row["cross_reference"]]["texts"]

    # Tools and SDK text outside the Cargo graph.
    rust = Path(command("rustc", "--print", "sysroot").strip()) / "share/doc/rust"
    for title in ["MIT", "Apache-2.0", "LLVM-exception", "Unicode-3.0"]:
        add(special.setdefault("rust", []), "Rust 1.100.0", title + ".txt", (rust / "licenses" / (title + ".txt")).read_bytes())
    lib = (rust / "COPYRIGHT-library.html").read_bytes()
    special["rust_library_input_sha256"] = sha(lib)
    # Collapse repeated license bodies without removing the file/author references.
    def replace(m):
        body = html.unescape(m.group(1))
        if not body.strip():
            return ""
        digest = sha(normalize(body).encode())
        value = texts.setdefault(digest, {"text": normalize(body), "owners": []})
        if "Rust 1.100.0 standard library" not in value["owners"]:
            value["owners"].append("Rust 1.100.0 standard library")
        return "\nLicense text SHA-256 " + digest + "\n"
    library = re.sub(r"<pre[^>]*>(.*?)</pre>", replace, lib.decode(), flags=re.S)
    library = re.sub(r'<a href="(https?://[^"]+)">([^<]+)</a>', r"\2 (\1)", library)
    library = html.unescape(re.sub(r"<[^>]+>", "", library))
    library = re.sub(r"\n\s*\n", "\n\n", library)
    add(special["rust"], "Rust 1.100.0 standard library", "COPYRIGHT-library.html (plain text index)", library.encode())
    sdk = upstream["webview2"]
    add(special.setdefault("WebView2", []), "Microsoft.Web.WebView2 " + sdk["version"],
        sdk["url"], sdk["license"].encode())
    output = ["Third-party notices for Universal Calculator (DARS) 1.0.0", "",
              "The inventory covers more packages than a single binary. See THIRD_PARTY_NOTICES.md.",
              "Use the SHA-256 labels below to find the source texts indexed in inventory.json.", ""]
    for digest, info in sorted(texts.items()):
        output.extend(["=" * 72, "Text SHA-256 " + digest, *sorted(set(info["owners"])), "", info["text"]])
    blob = "\n".join(output).encode()
    result = {
        "source": SOURCE, "sbom_sha256": sha(SBOM.read_bytes()), "scope": "Windows x64 review, all locked sources and selected target graphs",
        "upstream_sha256": sha((NOTICES / "upstream.json").read_bytes()),
        "notice_sha256": sha(blob), "unique_texts": len(texts), "components": records, "supplements": special,
        "local_production_build": assets(),
    }
    return {"inventory.json": dumped(result), "NOTICES.txt": blob}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--npm-cache", type=Path, default=ROOT / ".tooling/npm-cache")
    args = parser.parse_args()
    for name, content in collect(args.npm_cache, args.check).items():
        dest = NOTICES / name
        if args.check:
            assert dest.read_bytes().replace(b"\r\n", b"\n") == content, name
        else:
            dest.write_bytes(content)
        print(name, len(content), sha(content))
