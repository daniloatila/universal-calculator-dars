"""Verify the branch-local navigation using POSIX paths and case-sensitive Git names."""
from pathlib import Path
import json
import re
import subprocess
from urllib.parse import unquote, urlsplit
import posixpath
from hashlib import sha256

root = Path(__file__).resolve().parents[2]
files = set(subprocess.check_output(["git","ls-files","-z","--cached","--others","--exclude-standard"],
                                   cwd=root).decode().split("\0"))
docs = sorted(f for f in files if f.endswith(".md") and (
    f.startswith(("docs/en/", "docs/pt-BR/", "evidence/objective-08/", ".github/"))
    or f in {"docs/distribution.md", "docs/cli-sdk.md"}
    or "/" not in f))
errors, relative, remote = [], [], set()
for name in docs:
    md = (root / name).read_text(encoding="utf8")
    for match in re.finditer(r"!?\[[^\]\n]*\]\(([^)\n ]+)(?: [^)\n]+)?\)", md):
        url = match.group(1).strip("<>")
        target = urlsplit(url)
        if target.scheme or target.netloc:
            remote.add(url)
            continue
        if not target.path:
            continue
        path = posixpath.normpath(posixpath.join(posixpath.dirname(name),unquote(target.path)))
        if path not in files and not any(item.startswith(path + "/") for item in files):
            errors.append([name,path])
        else:
            relative.append([name,path])
if errors:
    raise SystemExit(json.dumps(errors, indent=1))
out = {"scope": "Root, bilingual project guides, templates and Objective 08. Case-sensitive relative file destinations. No fragment or remote availability assertion.",
       "command":"python -B scripts/objective-08/links.py", "documents":docs, "local_links":len(relative),
       "distinct_remote_destinations":len(remote), "missing":errors,
       "sorted_local_pairs_sha256":sha256(json.dumps(sorted(relative),separators=(",",":")).encode()).hexdigest()}
(root / "evidence/objective-08/documentation/links.json").write_text(
    json.dumps(out,indent=2)+"\n",encoding="utf8",newline="\n")
print(len(docs),len(relative))
