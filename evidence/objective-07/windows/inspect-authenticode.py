"""Read Windows publisher status from the exact hosted NSIS, MSI and portable executables."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

RUN = int(sys.argv[1])
PROJECT = Path(__file__).resolve().parents[3]
CACHE = PROJECT / f"artifacts/objective-07/native-ci-runs/{RUN}"
DESTINATION = Path(__file__).resolve().parent
POWERSHELL = """
$ErrorActionPreference='Stop'
$s=Get-AuthenticodeSignature -LiteralPath $env:DARS_REVIEW_SIGNATURE_FILE
[ordered]@{status=$s.Status.ToString(); signature_type=$s.SignatureType.ToString();
           signer_thumbprint=$s.SignerCertificate.Thumbprint} | ConvertTo-Json -Compress
"""


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def signing(path):
    shell = shutil.which("pwsh") or "powershell.exe"
    output = subprocess.check_output([shell, "-NoProfile", "-Command", POWERSHELL],
                                     env={**os.environ, "DARS_REVIEW_SIGNATURE_FILE": str(path)})
    return json.loads(output)


rows = []
for triple in ("x86_64-pc-windows-msvc", "aarch64-pc-windows-msvc"):
    receipt = json.loads((DESTINATION / (triple + ".json")).read_bytes())
    if receipt["run"].rsplit("/", 1)[-1] != str(RUN):
        raise ValueError("Restore and collect the two Windows receipts from this run first")
    folder = CACHE / ("candidate-" + triple)
    packages = [f for f in receipt["files"] if Path(f["name"]).suffix.lower() in {".exe", ".msi", ".zip"}]
    if sorted(Path(f["name"]).suffix.lower() for f in packages) != [".exe", ".msi", ".zip"]:
        raise ValueError("Expected one NSIS, one MSI and one portable distribution")
    for package in packages:
        path = folder / package["name"]
        if path.parent != folder or path.is_symlink() or digest(path) != package["sha256"]:
            raise ValueError("Native package differs from the collected receipt")
        row = {"target": triple, "source": receipt["commit"], "archive_id": receipt["artifact_id"],
               "package": path.name, "package_sha256": package["sha256"]}
        if path.suffix == ".zip":
            with ZipFile(path) as archive, tempfile.TemporaryDirectory(dir=CACHE) as work:
                member = archive.getinfo("dars-desktop.exe")
                target = Path(work) / member.filename
                with archive.open(member) as source, target.open("xb") as out:
                    shutil.copyfileobj(source, out)
                row.update(executable_member=member.filename, executable_sha256=digest(target),
                           publisher=signing(target))
        else:
            row["publisher"] = signing(path)
        rows.append(row)
report = {"run": RUN, "method": "Get-AuthenticodeSignature on physical Windows, files inspected without execution",
          "products": rows}
(DESTINATION / f"authenticode-{RUN}.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
