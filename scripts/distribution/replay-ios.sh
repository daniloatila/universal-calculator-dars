#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_ACTIONS" == true && "$(uname -s)" == Darwin ]]
stage="$(mktemp -d "$RUNNER_TEMP/dars-ios-replay.XXXXXX")"
out="$PWD/artifacts/ios-replay"
mkdir -p "$out"
python3 scripts/distribution/prepare-ios-replay.py "$1" "$stage" "$out"
arch="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["binary_headers"]["architecture"])' "$out/source.json")"
case "$(uname -m):$arch" in
  arm64:aarch64|x86_64:x86_64) ;;
  *) echo "Simulator binary ($arch) does not match the runner CPU ($(uname -m))" >&2; exit 1 ;;
esac
ditto -x -k "$stage/simulator/dars-simulator-app.zip" "$stage/application"
apps=("$stage"/application/*.app)
[[ ${#apps[@]} -eq 1 && -d "${apps[0]}" ]]
command -v xcodegen >/dev/null || brew install xcodegen
cp -R scripts/distribution/ios-xcui "$stage/xcui"
(cd "$stage/xcui" && xcodegen generate)
if [[ ${DARS_IOS_NATIVE_IPAD_ONLY:-false} == true ]]; then
  exec python3 scripts/distribution/ios-xcui.py "$out" native-ipad "${apps[0]}" \
    "$stage/xcui/DARSReview.xcodeproj" "$stage/frontend"
fi
DARS_IOS_XCUI="$stage/xcui/DARSReview.xcodeproj" DARS_SAFARI_DIST="$stage/frontend" \
  python3 scripts/distribution/smoke.py ios "$out" "${apps[0]}"
