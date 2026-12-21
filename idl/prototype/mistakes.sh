#!/bin/bash
# Applies one mistake at a time to a copy of the example and prints what the front end or the
# checker says. run.sh writes the output to idl/out/mistakes.out; it sets $LUA.
set -uo pipefail
cd "$(dirname "$0")/../.."
P=$PWD/idl/prototype
FILES=$(cat "$P/files.txt")
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

try() { # try <title> <file> <sed expression>
  rm -rf "$T/x" && cp -r idl/example "$T/x"
  sed -i "$3" "$T/x/$2"
  if cmp -s "idl/example/$2" "$T/x/$2"; then
    echo "mistakes.sh: \"$1\" did not change $2" >&2
    exit 1
  fi
  echo "== $1"
  # shellcheck disable=SC2086  # one argument per spec file
  if "$LUA" "$P/eval.lua" "$T/x" $FILES >"$T/ir.json" 2>"$T/err"; then
    python3 "$P/check.py" "$T/ir.json" 2>&1 | sed 's/^/   /'
  else
    sed 's/^/   /' "$T/err"
  fi
}

try "intensity stored in 8 bits" idl/perception/repr.lua 's/intensity = unorm16,/intensity = unorm8, /'
try "a capacity below the model's maximum" idl/perception/repr.lua 's/capacity = 128 \* 1024,/capacity = 100000,/'
try "the model raises its maximum, the representation does not follow" idl/perception/model.lua \
  's/max = 128 \* 1024 }/max = 256 * 1024 }/'
try "a typo in a read path" apps/object_tracker/profiles.lua 's/"points\[\].position",/"points[].postion",/'
try "the health stage stops writing quality" apps/lidar_driver/profiles.lua \
  's/write = { "blocked", "quality" }/write = { "blocked" }/'
try "two processes share a uid" deploy/two_apps.lua 's/uid = 1202/uid = 1201/'
try "a port bound to an instance of the wrong interface" deploy/vehicle.lua 's/ego_input = "chassis"/ego_input = v.lidars/'
try "an unknown record name" idl/perception/model.lua 's/position  = Vec3,/position  = Vec4,/'
try "an imported name with a typo" idl/perception/model.lua 's/temperature = q.Temperature,/temperature = q.Temprature,/'
try "a missing comma" idl/perception/model.lua 's/range = {0, 127} },  /range = {0, 127} }   /'
try "a spec that reaches for the operating system" deploy/l2.lua 's/^local vehicle/os.execute("true")\nlocal vehicle/'
try "a spec that never ends" deploy/l3.lua 's/^local vehicle/while true do end\nlocal vehicle/'
