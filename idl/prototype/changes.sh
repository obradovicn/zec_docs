#!/bin/bash
# Changes as they would arrive in pull requests, each applied to a copy of the example, and the
# impact the prototype reports for it. run.sh writes the output to idl/out/changes.out; it sets $LUA.
set -uo pipefail
cd "$(dirname "$0")/../.."
P=$PWD/idl/prototype
FILES=$(cat "$P/files.txt")
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
# shellcheck disable=SC2086  # one argument per spec file
"$LUA" "$P/eval.lua" idl/example $FILES >"$T/base.json" || exit 1

fresh() { rm -rf "$T/x" && cp -r idl/example "$T/x"; }

change() { # change <title> [spec files to evaluate in addition]: the copy in $T/x against the example
  echo "== $1"
  diff -rq idl/example "$T/x" |
    sed -E "s|^Files idl/example/(.*) and .* differ$|   changed  \1|; s|^Only in $T/x/?(.*): (.*)$|   added    \1/\2|"
  shift
  rm -f "$T/out"
  # shellcheck disable=SC2086
  if "$LUA" "$P/eval.lua" "$T/x" $FILES "$@" >"$T/new.json" 2>"$T/err" &&
    python3 "$P/check.py" "$T/new.json" --impact "$T/base.json" >"$T/out" 2>&1; then
    sed 's/^/   /' "$T/out"
  else
    cat "$T/err" "$T/out" 2>/dev/null | sed 's/^/   /'
  fi
}

fresh
sed -i 's/intensity = unorm16,  /intensity = f32,      /' "$T/x/idl/perception/repr.lua"
change "the performance team stores intensity as f32"

fresh
mkdir -p "$T/x/apps/lane_detector"
cat >"$T/x/apps/lane_detector/profiles.lua" <<'EOF'
-- apps/lane_detector/profiles.lua · owner: lane detection team
access "lane_input" {
  on = "Lidar.points", delivery = "latest", hold = 1,
  read = { "stamp", "points[].position", "points[].intensity", "points[].valid" },
}
EOF
sed -i 's|^    process "recorder"|    process "lane_detector"   { integrity = "QM", uid = 1205, ports = { lane_input = v.lidars } },\n    process "recorder"|' \
  "$T/x/deploy/vehicle.lua"
change "a lane detector joins the vehicle deployments" apps/lane_detector/profiles.lua

fresh
sed -i 's|^  quality = optional(q.Ratio),|  quality = optional(q.Ratio),\n  rain    = optional(q.Ratio),                                -- share of echoes from rain drops|' \
  "$T/x/idl/perception/model.lua"
change "the model gains a field, the representation does not"

sed -i 's|^    quality = f32 { absent = "nan" },|    quality = f32 { absent = "nan" },\n    rain    = f32 { absent = "nan" },|; s|  cold   = { "blocked", "frame" },|  cold   = { "blocked", "frame", "rain" },|' \
  "$T/x/idl/perception/repr.lua"
sed -i 's/write = { "blocked", "quality" }/write = { "blocked", "quality", "rain" }/' "$T/x/apps/lidar_driver/profiles.lua"
change "... then the representation and the health stage follow"
