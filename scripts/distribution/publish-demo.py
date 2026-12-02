"""Publish only the static development demo produced from a verified GitHub Actions run."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile
import re
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]
REPO = "daniloatila/universal-calculator-dars"
BRANCH = "codex/objective-07-distribution-updates"

def command(*args, data=None):
    return subprocess.check_output(list(args), input=data, cwd=ROOT)

def cli(*args): return command(*args).decode().strip()
def api(path): return json.loads(command("gh","api","repos/"+REPO+"/"+path))
def tree(entries):
    return command("git","mktree",data="".join(mode+" "+kind+" "+oid+"\t"+name+"\n" for mode,kind,oid,name in entries).encode()).decode().strip()
def blob(data): return command("git","hash-object","-w","--stdin",data=data).decode().strip()
def sha(data): return hashlib.sha256(data).hexdigest()

def main():
    if not __debug__:
        raise RuntimeError("Verification requires a standard Python interpreter without optimization flags")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("run",type=int)
    parser.add_argument("--publish",action="store_true")
    args=parser.parse_args()
    if not re.fullmatch("[0-9a-f]{40}",args.commit): raise ValueError("Expected full source commit")
    remote=cli("git","remote","get-url","origin")
    assert remote in ("https://github.com/"+REPO+".git","https://github.com/"+REPO)
    run=api("actions/runs/"+str(args.run))
    assert run["head_sha"]==args.commit and run["head_branch"]==BRANCH and run["head_repository"]["full_name"]==REPO
    assert run["path"].split("@")[0] in (".github/workflows/distribution.yml",".github/workflows/ci.yml")
    jobs=api(f"actions/runs/{args.run}/jobs?per_page=100")["jobs"]
    assert any(j["name"].split(" / ")[-1]=="frontend" and j["conclusion"]=="success" for j in jobs)
    art=[a for a in api(f"actions/runs/{args.run}/artifacts?per_page=100")["artifacts"] if a["name"]=="candidate-frontend" and not a["expired"]]
    assert len(art)==1
    artifact=art[0]
    with tempfile.TemporaryDirectory(dir=ROOT/"artifacts") as stage:
        archive=Path(stage)/"frontend.zip"
        with archive.open("wb") as dest: subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{artifact['id']}/zip"],stdout=dest,check=True)
        assert "sha256:"+sha(archive.read_bytes())==artifact["digest"]
        with zipfile.ZipFile(archive) as bundle:
            assert set(bundle.namelist())=={"SHA256SUMS","frontend.tar.gz"}
            packed=bundle.read("frontend.tar.gz")
            assert bundle.read("SHA256SUMS").decode().split()==[sha(packed),"frontend.tar.gz"]
        files={}
        with tarfile.open(fileobj=io.BytesIO(packed),mode="r:gz") as tar:
            for entry in tar:
                if entry.isdir(): continue
                name=entry.name.removeprefix("./")
                assert entry.isfile() and name not in files and entry.size < 20*1024*1024
                assert re.fullmatch(r"(?:index\.html|dars-worker\.js|manifest\.webmanifest|dars(?:-192\.png|-512\.png|\.svg)|assets/[A-Za-z0-9_.-]+\.(?:js|css|wasm|svg|woff2|png))",name),name
                files[name]=tar.extractfile(entry).read()
        assert len([k for k in files if k.endswith(".wasm")])==22 and b"Content-Security-Policy" in files["index.html"]
    files["source.json"]=(json.dumps({"channel":"development","commit":args.commit,"ci":run["html_url"],"artifact_sha256":artifact["digest"]},indent=2)+"\n").encode()
    assets=tree([("100644","blob",blob(data),name.split("/")[1]) for name,data in files.items() if name.startswith("assets/")])
    candidate=tree([("100644","blob",blob(data),name) for name,data in files.items() if "/" not in name]+[("040000","tree",assets,"assets")])
    previous=cli("git","ls-remote","origin","refs/heads/gh-pages")
    parents=[]
    root_entries={}
    if previous:
        prior=previous.split()[0]
        cli("git","fetch","origin","refs/heads/gh-pages")
        assert cli("git","rev-parse","FETCH_HEAD")==prior
        parents=["-p",prior]
        for row in cli("git","ls-tree",prior).splitlines():
            meta,name=row.split("\t",1)
            root_entries[name]=(*meta.split(),name)
        assert "candidate" in root_entries and "source.json" in cli("git","ls-tree","--name-only",prior+":candidate").splitlines()
    root_entries[".nojekyll"]=("100644","blob",blob(b""),".nojekyll")
    root_entries["candidate"]=("040000","tree",candidate,"candidate")
    root_entries.setdefault("index.html",("100644","blob",blob(b'<!doctype html><html lang="en"><meta charset="utf-8"><title>DARS</title><h1>Universal Calculator</h1><p><a href="candidate/?demo=finance">Open the development calculator with a sample workflow</a></p></html>'),"index.html"))
    target=tree(root_entries.values())
    receipt={"source":args.commit,"run":run["html_url"],"archive_digest":artifact["digest"],"files":len(files),
             "tree":target,"candidate_tree":candidate,"service_worker_sha256":sha(files["dars-worker.js"])}
    if args.publish:
        if not previous or cli("git","rev-parse",prior+"^{tree}")!=target:
            an=cli("git","show","-s","--format=%an",args.commit)
            ae=cli("git","show","-s","--format=%ae",args.commit)
            current=cli("git","-c","user.name="+an,"-c","user.email="+ae,"commit-tree",target,*parents,"-m","Deploy audited development calculator "+args.commit[:12])
            cli("git","push","origin",current+":refs/heads/gh-pages")
        else: current=prior
        assert cli("git","ls-remote","origin","refs/heads/gh-pages").split()[0]==current
        receipt["published_commit"]=current
    print(json.dumps(receipt))
if __name__ == "__main__": main()
