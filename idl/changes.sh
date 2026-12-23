#!/bin/bash
# Changes as they would arrive in pull requests, each applied to a copy of zec_direct's examples/idl (or of the change
# before it, once merged): the lines it changes and the impact zidl reports for it. run.sh writes the
# output to idl/out/changes.out; it sets $LUA and $ZD, the zec_direct checkout.
set -uo pipefail
cd "$(dirname "$0")/.."
E=$ZD/examples/idl
ZIDL=$ZD/tools/zidl/zidl.lua
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
"$LUA" "$ZIDL" "$E" check >/dev/null || exit 1

# A change starts from the example, or (after merge) from the change before it, and is compared with that.
fresh() { rm -rf "$T/x" && cp -r "$E" "$T/x" && FROM=$E; }
merge() { rm -rf "$T/prev" && cp -r "$T/x" "$T/prev" && FROM=$T/prev; }

show() { # the lines the change removes (-) and adds (+), file by file
  diff -rqN "$FROM" "$T/x" | sed -E "s|^Files $FROM/(.*) and .* differ$|\1|" | while IFS= read -r f; do
    if [ -e "$FROM/$f" ]; then echo "   $f"; else echo "   $f (new)"; fi
    diff -U0 -N "$FROM/$f" "$T/x/$f" | tail -n +3 | grep -v '^@@' | sed 's/^/     /'
  done
}

change() { # change <title>: the copy in $T/x against $FROM
  echo "== $1"
  show
  "$LUA" "$ZIDL" "$T/x" impact "$FROM" 2>&1 | sed 's/^/   /' || true # so are findings
}

fresh
sed -i 's/intensity = unorm16,  /intensity = f32,      /' "$T/x/idl/perception/repr.lua"
change "the performance team stores intensity as f32"

fresh
mkdir -p "$T/x/apps/lane_detector"
cat >"$T/x/apps/lane_detector/io.lua" <<'LUA'
-- apps/lane_detector/io.lua · owner: lane detection team
app "lane_detector"

subscriber "lane_input" {
  channel = "lidar_driver/front/points",
  read    = { "stamp", "points[].position", "points[].intensity", "points[].valid" },
}
LUA
sed -i 's|^    process "recorder"|    process "lane_detector"   { integrity = "QM", uid = 1205 },\n    process "recorder"|' \
  "$T/x/deploy/vehicle.lua"
change "a lane detector joins the vehicle deployments, in the slot kept free"

fresh
sed -i 's|^    channel "lidar_driver/front/status"|    channel "log:lidar_driver/front/points" { model = "PointCloud", repr = "protobuf", transport = "logger" },\n&|' \
  "$T/x/deploy/vehicle.lua"
change "the integrator sends the vehicle's scans to the data logger too"

fresh
sed -i 's|^  quality = optional(q\.Ratio),.*|&\n  rain    = optional(q.Ratio),                                -- share of echoes from rain drops|' \
  "$T/x/idl/perception/model.lua"
change "the model gains a field, the representation does not"

sed -i 's|^    quality = f32 { absent = "nan" },.*|&\n    rain    = f32 { absent = "nan" },|; s|  cold   = { "blocked", "frame" },        |  cold   = { "blocked", "frame", "rain" },|' \
  "$T/x/idl/perception/repr.lua"
change "... then the representation follows"

fresh
sed -i 's/repr = "columns",  transport = "shm" }/repr = "columns",  transport = "shm_sealed" }/' "$T/x/deploy/two_apps.lua"
sed -i 's/repr = "columns", transport = "shm",$/repr = "columns", transport = "shm_sealed",/' "$T/x/deploy/vehicle.lua"
change "the integrator seals the points channel in every deployment"

merge
sed -i 's/wake       = true,                  /wake       = true, snapshot = false,/' "$T/x/apps/ground_filter/io.lua"
change "... then the ground filter team reads in place"
