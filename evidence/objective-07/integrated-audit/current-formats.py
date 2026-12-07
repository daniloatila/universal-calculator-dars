"""Run the approved proof/field oracles with the candidate version and current binary."""
import argparse
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"artifacts/objective-07/format-replay"
EVIDENCE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("source")
args=parser.parse_args()
sha=subprocess.check_output(["git","rev-parse","--verify",args.source+"^{commit}"],cwd=ROOT,text=True).strip()
assert sha==args.source
inputs=["crates","Cargo.toml","Cargo.lock","rust-toolchain.toml","apps/web","schemas","tests","evidence/objective-06/revision-01/verify-finance-transfers.mjs","evidence/objective-06/revision-02/collect-dimensional.mts"]
subprocess.run(["git","diff","--quiet",sha,"--",*inputs],cwd=ROOT,check=True)
assert not subprocess.check_output(["git","ls-files","--others","--exclude-standard","--",*inputs],cwd=ROOT)
OUT.mkdir(parents=True,exist_ok=True)
previous=ROOT/"evidence/objective-06"
oracle=(previous/"revision-02/collect-dimensional.mts").read_text(encoding="utf8")
assert oracle.count("engine_version==='0.6.2'")==2
version=json.loads((ROOT/"apps/desktop/tauri.conf.json").read_bytes())["version"]
assert version=="0.9.0"
adapted=OUT/"dimension-oracle.mts"
adapted.write_text(oracle.replace("engine_version==='0.6.2'","engine_version==='0.9.0'"),encoding="utf8")
command=["node","--experimental-strip-types"]
subprocess.run(command+[str(adapted),sha,str(OUT/"dimensions.json")],cwd=ROOT,check=True)
dimensions=json.loads((OUT/"dimensions.json").read_bytes())
assert len(dimensions["verified"])==17 and len(dimensions["rejected"])==13
financial=json.loads(subprocess.check_output(command+[str(previous/"revision-01/verify-finance-transfers.mjs")],cwd=ROOT))
assert financial["total_top_level_projections"]==306 and financial["valid_recipes"]==108
assert dimensions["cli_sha256"]==financial["release_cli_sha256"]
receipt={"source":sha,"cli_sha256":dimensions["cli_sha256"],"dimensional_oracle":"Objective 06 revision 02, only expected engine_version updated to the version in tauri.conf.json",
         "valid_plans":len(dimensions["verified"]),"invalid_plans":len(dimensions["rejected"]),"targeted_node_tests":dimensions["targeted_tests_passed"],
         "financial_oracle":"Objective 06 revision 01, original script","financial_field_projections":financial["total_top_level_projections"],
         "valid_financial_recipes":financial["valid_recipes"],"fixtures_sha256":financial["fixtures_sha256"]}
(EVIDENCE/"current-formats.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8",newline="\n")
print(json.dumps(receipt))
