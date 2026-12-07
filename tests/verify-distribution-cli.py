"""Verify the candidate CLI through argv, redirected files and pipes."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

executable = str(Path(sys.argv[1]).resolve())
def call(args, data=b"", code=0):
    proc = subprocess.run([executable, *args], input=data, capture_output=True, timeout=20)
    assert proc.returncode == code, (args, proc.returncode, proc.stderr[:300])
    return proc

def parsed(args, data=b"", code=0):
    proc = call(args, data, code)
    assert not proc.stderr, proc.stderr
    return json.loads(proc.stdout)

assert call(["--version"]).stdout.strip() == b"dars 0.9.1"
assert b"dars replay" in call(["--help"]).stdout
assert call(["tool"], code=2).stderr and not call(["tool"], code=2).stdout
catalog = parsed(["capabilities"])
assert catalog["schema"] == 1 and len(catalog["modules"]) == 22
assert parsed(["eval","-"], b"9007199254740993+1/3")["exact"] == "27021597764222980/3"
assert parsed(["eval","-"], b"x"*4097,1)["code"] == "input_limit"
assert parsed(["proof","-"], b"\xff",1)["code"] == "invalid_encoding"
item = {"schema":1,"module":"financial","operation":"compound_interest","input":json.dumps({"principal":"10000","rate":"0.01","periods":12}),"options":{}}
tool = json.dumps(item).encode()
assert parsed(["tool","-"],tool)["proof"]["module"] == "financial"
for record in (parsed(["proof","1/3"]),parsed(["tool-record","-"],tool)):
    def replay(value, code): return parsed(["replay","-"],json.dumps(value).encode(),code)
    assert replay(record,0)==record
    record["proof"]["result"]="0"
    assert replay(record,1)["code"]=="proof_mismatch"
    record["proof"]["engine_version"]="0.6.2"
    assert replay(record,1)["code"]=="historical_record"
assert parsed(["replay","-"],b"x"*262145,1)["code"]=="input_limit"
assert parsed(["eval","-"],b"4/0",1)["code"]=="division_by_zero"
interrupted = None
if os.name == "posix":
    with subprocess.Popen([executable,"proof","-"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as pending:
        pending.send_signal(signal.SIGINT)
        interrupted=pending.wait(timeout=5)==-signal.SIGINT
        assert interrupted and not pending.stdout.read()
result={"version":"0.9.1","modules":len(catalog["modules"]),"operations":sum(map(len,catalog["modules"].values())),
        "exact":"27021597764222980/3","replays":["standard","financial"],"tamper":"proof_mismatch",
        "previous_version":"historical_record","bounded_stdin":True,"posix_sigint":interrupted,"os":sys.platform}
print(json.dumps(result))
