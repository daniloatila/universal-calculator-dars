#!/usr/bin/env bash
# Install the exact RPM in an isolated Fedora userspace of the native runner architecture.
set -euo pipefail
: "${GITHUB_ACTIONS:?requires disposable hosted runner}"
out="$(cd artifacts/native && pwd)"
image=registry.fedoraproject.org/fedora@sha256:d679bc1a27b03f6ef411f3dc3864ee5823c5ef4275a6992fe59e1d38e58547d3
docker run --rm --mount "type=bind,source=$out,target=/review,readonly" "$image" bash -euo pipefail -c '
  files=(/review/*.rpm)
  test "${#files[@]}" = 1
  package=$(rpm -qp --queryformat "%{NAME}" "${files[0]}")
  version=$(rpm -qp --queryformat "%{VERSION}" "${files[0]}")
  test "$version" = "0.9.0"
  dnf -y install "${files[0]}"
  rpm -V "$package"
  binary=$(rpm -ql "$package" | awk "/^\\/usr\\/bin\\/[^\\/]+$/{print}")
  test -x "$binary"
  required=$(ldd "$binary")
  if grep -q "not found" <<<"$required"; then exit 1; fi
  dnf -y remove "$package"
  test ! -e "$binary"
'
python3 - "$out" "$image" <<'PY'
import json,platform,sys
from pathlib import Path
facts={"schema":1,"userspace":"Fedora Linux 44","isolation":"OCI container on hosted Ubuntu",
       "image":sys.argv[2],"machine":platform.machine(),
       "rpm":["package identity","dnf install","RPM verification","dynamic libraries resolved","dnf remove"]}
(Path(sys.argv[1])/"fedora-rpm.json").write_text(json.dumps(facts,indent=2)+"\n")
PY
