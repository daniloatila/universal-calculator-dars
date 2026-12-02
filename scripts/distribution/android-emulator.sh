#!/usr/bin/env bash
set -euo pipefail
: "${ANDROID_HOME:?Android SDK required}"
out="$(pwd)/artifacts/native"
(cd "$out" && sha256sum -c SHA256SUMS)
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
export ANDROID_SERIAL=emulator-5554
export ANDROID_AVD_HOME="${RUNNER_TEMP:?}/dars-avd"
mkdir -p "$ANDROID_AVD_HOME"
image='system-images;android-35;google_apis;x86_64'
# QEMU links libpulse at process startup even with emulated audio disabled.
sudo apt-get update -qq
sudo apt-get install -y libpulse0 libxkbcommon-x11-0 libxcb-cursor0 libgl1 python3-pil
sdkmanager "$image" 'emulator' 'platform-tools'
avdmanager create avd --force --name dars-review --package "$image" --device pixel <<<no
# Keep the isolated test disk within the space budget of a hosted runner.
sed -i '/^disk.dataPartition.size=/d' "$ANDROID_AVD_HOME/dars-review.avd/config.ini"
echo 'disk.dataPartition.size=2G' >> "$ANDROID_AVD_HOME/dars-review.avd/config.ini"
if [[ -c /dev/kvm && ! -w /dev/kvm ]]; then sudo setfacl -m "u:$(id -un):rw" /dev/kvm; fi
emu="$ANDROID_HOME/emulator/emulator"
log="$RUNNER_TEMP/dars-emulator.log"
if ! "$emu" -version > "$log" 2>&1; then
  cat "$log" >&2
  echo '{"status":"emulator-loader-failed","api":35,"abi":"x86_64"}' > "$out/emulator-startup.json"
  exit 1
fi
cat "$log"
"$emu" -accel-check
adb start-server
free_mb="$(df -Pm "$ANDROID_AVD_HOME" | awk 'END {print $4}')"
"$emu" -avd dars-review -port 5554 -accel on -gpu software -no-window -no-audio \
  -no-snapshot -no-boot-anim -cores 2 -memory 2048 -camera-back none -camera-front none \
  > "$log" 2>&1 &
emulator_pid=$!
trap 'timeout 10 adb emu kill >/dev/null 2>&1 || kill "$emulator_pid" 2>/dev/null || true' EXIT
started=$SECONDS
state=startup
while (( SECONDS - started < 420 )); do
  if ! kill -0 "$emulator_pid" 2>/dev/null; then state=emulator-exited; break; fi
  if [[ "$(timeout 5 adb get-state 2>/dev/null || true)" = device ]]; then
    state=booting
    if [[ "$(timeout 5 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)" = 1 ]] &&
       timeout 5 adb shell pm path android 2>/dev/null | grep -q '^package:'; then state=ready; break; fi
  fi
  sleep 2
done
python3 - "$out/emulator-startup.json" "$state" "$((SECONDS - started))" "$free_mb" "$log" <<'PY'
import json, re, sys
from pathlib import Path
destination, status, seconds, space, log = sys.argv[1:]
lines = Path(log).read_text(errors="replace").splitlines()
categories = ("disk space", "hardware acceleration", "kvm", "missing", "panic", "fatal", "failed", "error")
diagnostics = [line for line in lines if any(word in line.lower() for word in categories)]
def sanitize(line):
    return re.sub(r"/[^\s]+", "<runner-path>", re.sub(r"\x1b\[[0-9;]*m", "", line))[:260]
receipt = dict(status=status, api=35, abi="x86_64", renderer="software", acceleration="kvm",
               elapsed_seconds=int(seconds), starting_free_mib=int(space),
               diagnostics=[sanitize(line) for line in diagnostics[-12:]])
Path(destination).write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps(receipt))
PY
test "$state" = ready
adb shell input keyevent 82
python3 scripts/distribution/smoke.py android "$out"
