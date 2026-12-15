"""Verify the deployed candidate's files, GitHub Pages build and browser receipt."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urljoin
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REPO = "daniloatila/universal-calculator-dars"
BASE = "https://daniloatila.github.io/universal-calculator-dars/candidate/"


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"], cwd=ROOT))


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main():
    global HERE
    if "--web-fix" in sys.argv:
        HERE = HERE.parent / "web-fix"
    published = json.loads(Path(sys.argv[1]).read_bytes())
    pre = json.loads((HERE / "pages-preflight.json").read_bytes())
    public = json.loads((HERE / "public-demo.json").read_bytes())
    for field in ["source", "run", "archive_digest", "candidate_tree", "tree", "files", "service_worker_sha256"]:
        assert pre[field] == published[field], field
    assert public["source"] == published["source"] and public["service_worker_sha256"] == pre["service_worker_sha256"]
    assert public["artifact_sha256"] == pre["archive_digest"] and public["result"] == "21*2 = 42"
    pages = api("pages")
    build = api("pages/builds/latest")
    revision = published["published_commit"]
    assert build["commit"] == revision and build["status"] == pages["status"] == "built"
    deployments = [r for r in api("actions/runs?head_sha=" + revision)["workflow_runs"]
                   if r["head_sha"] == revision and "pages" in r["name"].lower() and r["conclusion"] == "success"]
    assert deployments, "Waiting for the Pages deployment confirmation"
    names = subprocess.check_output(["git", "ls-tree", "-rz", "--name-only", published["candidate_tree"]],
                                    cwd=ROOT).decode().split("\0")
    names = sorted((name for name in names if name and name != "source.json"), key=str.lower)

    def retrieve(name):
        url = urljoin(BASE, name)
        assert url.startswith(BASE)
        with urlopen(Request(url, headers={"Accept-Encoding":"identity"}), timeout=30) as response:
            assert response.status == 200 and response.geturl() == url
            payload = response.read(20 * 1024 * 1024 + 1)
        assert len(payload) <= 20 * 1024 * 1024
        return (len(payload), sha256(payload).digest())

    combined = sha256()
    total = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, (length, digest) in zip(names, pool.map(retrieve, names), strict=True):
            total += length
            combined.update(name.encode() + b"\0" + digest)
    assert len(names) == pre["runtime"]["runtime_files"]
    assert combined.hexdigest() == pre["runtime"]["sorted_path_nul_raw_sha256_set_sha256"]
    receipt = {**published, "pages":{k:pages[k] for k in ["build_type","html_url","source","status"]},
               "build":{k:build[k] for k in ["commit","status","updated_at"]},
               "deployment":{k:deployments[0][k] for k in ["head_sha","conclusion","html_url"]},
               "runtime":{**pre["runtime"],"pages_commit":revision,"live_runtime_files":len(names),
                          "live_runtime_bytes":total,"live_runtime_digest":combined.hexdigest()}}
    save(HERE / "public-publish.json", receipt)
    print(json.dumps({"commit":revision,"runtime_files":len(names),"live_digest":combined.hexdigest()}))


if __name__ == "__main__":
    main()
