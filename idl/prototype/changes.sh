#!/bin/bash
# Changes as they would arrive in pull requests, each applied to a copy of the example (or of the change
# before it, once merged): the lines it changes and the impact the prototype reports for it. run.sh
# writes the output to idl/out/changes.out; it sets $LUA.
set -uo pipefail
cd "$(dirname "$0")/../.."
P=$PWD/idl/prototype
FILES=$(cat "$P/files.txt")
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
# shellcheck disable=SC2086  # one argument per spec file
"$LUA" "$P/eval.lua" idl/example $FILES >"$T/base.json" || exit 1

# A change starts from the example, or (after merge) from the change before it, and is compared with that.
fresh() { rm -rf "$T/x" && cp -r idl/example "$T/x" && FROM=idl/example BASE=$T/base.json; }
merge() { rm -rf "$T/prev" && cp -r "$T/x" "$T/prev" && cp "$T/new.json" "$T/prev.json" && FROM=$T/prev BASE=$T/prev.json; }

show() { # the lines the change removes (-) and adds (+), file by file
  diff -rqN "$FROM" "$T/x" | sed -E "s|^Files $FROM/(.*) and .* differ$|\1|" | while IFS= read -r f; do
    if [ -e "$FROM/$f" ]; then echo "   $f"; else echo "   $f (new)"; fi
    diff -U0 -N "$FROM/$f" "$T/x/$f" | tail -n +3 | grep -v '^@@' | sed 's/^/     /'
  done
}

change() { # change <title> [spec files to evaluate in addition]: the copy in $T/x against $BASE
  echo "== $1"
  show
  shift
  rm -f "$T/out"
  # shellcheck disable=SC2086
  if "$LUA" "$P/eval.lua" "$T/x" $FILES "$@" >"$T/new.json" 2>"$T/err" &&
    python3 "$P/check.py" "$T/new.json" --impact "$BASE" >"$T/out" 2>&1; then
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
cat >"$T/x/apps/lane_detector/io.lua" <<'EOF'
-- apps/lane_detector/io.lua · owner: lane detection team
subscriber "lane_input" {
  channel = "lidar.points", delivery = "latest", hold = 1,
  read = { "stamp", "points[].position", "points[].intensity", "points[].valid" },
}
EOF
sed -i 's|^    process "recorder"|    process "lane_detector"   { integrity = "QM", uid = 1205, connect = { lane_input = points } },\n    process "recorder"|' \
  "$T/x/deploy/vehicle.lua"
change "a lane detector joins the vehicle deployments, in the slot kept free" apps/lane_detector/io.lua

fresh
sed -i 's|^  quality = optional(q\.Ratio),.*|&\n  rain    = optional(q.Ratio),                                -- share of echoes from rain drops|' \
  "$T/x/idl/perception/model.lua"
change "the model gains a field, the representation does not"

sed -i 's|^    quality = f32 { absent = "nan" },.*|&\n    rain    = f32 { absent = "nan" },|; s|  cold   = { "blocked", "frame" },        |  cold   = { "blocked", "frame", "rain" },|' \
  "$T/x/idl/perception/repr.lua"
change "... then the representation follows"

fresh
sed -i 's/transport = "shm" }/transport = "shm_sealed" }/' "$T/x/deploy/two_apps.lua"
change "the integrator moves the topic to the sealed transport"

merge
sed -i 's/connect = { ground_input = "\/lidar_front\/points" }/connect = { ground_input = { to = "\/lidar_front\/points", snapshot = false } }/' \
  "$T/x/deploy/two_apps.lua"
change "... then the integrator lets the ground filter read them in place"
