#!/bin/bash
# Applies one mistake at a time to a copy of zec_direct's examples/idl and prints what zidl says. run.sh writes
# the output to idl/out/mistakes.out; it sets $LUA and $ZD, the zec_direct checkout.
set -uo pipefail
cd "$(dirname "$0")/.."
E=$ZD/examples/idl
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

try() { # try <title> <file> <sed expression>
  rm -rf "$T/x" && cp -r "$E" "$T/x"
  sed -i "$3" "$T/x/$2"
  if cmp -s "$E/$2" "$T/x/$2"; then
    echo "mistakes.sh: \"$1\" did not change $2" >&2
    exit 1
  fi
  echo "== $1"
  "$LUA" "$ZD/tools/zidl/zidl.lua" "$T/x" check 2>&1 | sed 's/^/   /' || true # findings are what this shows
}

try "intensity stored in 8 bits" idl/perception/repr.lua 's/intensity = unorm16,/intensity = unorm8, /'
try "the model raises its maximum, the representation does not follow" idl/perception/model.lua \
  's/max = 128 \* 1024 }/max = 256 * 1024 }/'
try "a column left out of order" idl/perception/repr.lua 's/"intensity", "ring", "valid" }/"intensity", "ring" }/'
try "columns for a map" idl/perception/repr.lua 's/blocked = sorted_columns {/blocked = columns {/'
try "a field left out of hot and cold" idl/perception/repr.lua 's/cold   = { "blocked", "frame" }/cold   = { "blocked" }/'
try "columns to the data logger" deploy/two_apps.lua 's/repr = "protobuf", transport = "logger"/repr = "columns",  transport = "logger"/'
try "a typo in a read path" apps/object_tracker/io.lua 's/"points\[\].position",/"points[].postion",/'
try "a typo in a channel name" apps/ground_filter/io.lua 's|"lidar_driver/front/points"|"lidar_driver/front/pionts"|'
try "two channel names that become the same topic" deploy/two_apps.lua \
  's|channel "lidar_driver/front/points"     {|channel "lidar_driver.front.points"     {|; s|^deploy "two_apps" {|&\n  channel "lidar_driver/front/points" { model = "PointCloud", transport = "shm" },|'
try "more subscribers than the channel has slots" deploy/vehicle.lua 's/slots = 4 }/slots = 2 }/'
try "the ASIL B filter reads the QM driver in place, unsealed" apps/ground_filter/io.lua \
  's/wake       = true,                  /wake       = true, snapshot = false,/'
try "plain C on a network transport" deploy/two_apps.lua 's/repr = "protobuf"/repr = "c"       /'
try "an age check on a model without a time" apps/object_tracker/io.lua \
  's/read = { "mode" } }/read = { "mode" }, validation = { max_age = "1s" } }/'
try "a CRC check on a channel without a CRC" deploy/vehicle.lua 's/, crc = true }/ }/'
try "a misspelled seal" platform/transports.lua 's/seal = true/sael = true/'
try "two processes share a uid" deploy/two_apps.lua 's/uid = 1202/uid = 1201/'
try "an unknown model name" idl/perception/model.lua 's/position  = Vec3,/position  = Vec4,/'
try "an imported name with a typo" idl/perception/model.lua 's/temperature = q.Temperature,/temperature = q.Temprature,/'
try "a missing comma" idl/perception/model.lua 's/range = {0, 127} },  /range = {0, 127} }   /'
try "a spec that reaches for the operating system" deploy/l2.lua 's/^local vehicle/os.execute("true")\nlocal vehicle/'
try "a spec that never ends" deploy/l3.lua 's/^local vehicle/while true do end\nlocal vehicle/'
try "room on a placeholder channel" deploy/two_apps.lua \
  's/repr = "protobuf", transport = "logger" }/repr = "protobuf", transport = "logger", history = 1 }/'
try "one publisher, two channels in shared memory" deploy/two_apps.lua \
  's/repr = "protobuf", transport = "logger" }/repr = "columns",  transport = "shm", slots = 1 }/'
