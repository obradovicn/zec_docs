#!/bin/bash
# Runs zidl from the zec_direct checkout (tools/zidl) on its example (examples/idl), and writes everything
# idl.html quotes to idl/out/. Needs Lua 5.4: $LUA, lua5.4 on the PATH, or else a copy built from source in
# idl/.lua/. The checkout is the one guide/site.json names (python3 idl/gen.py --root prints it).
# Afterwards regenerate the page: python3 idl/gen.py
set -euo pipefail
cd "$(dirname "$0")/.."
ZD=$(python3 idl/gen.py --root)
O=idl/out

find_lua() {
  if [ -n "${LUA:-}" ]; then echo "$LUA"; return; fi
  local c path
  for c in lua5.4 lua54 lua; do
    path=$(type -P "$c") || continue # programs only, not shell functions
    if "$path" -v 2>&1 | grep -q '^Lua 5\.4'; then echo "$path"; return; fi
  done
  local v=5.4.7 sum=9fbf5e28ef86c69858f6d3d34eccc32e911c1a28b4120ff3e84aaa70cfbf1e30 dir=idl/.lua
  if [ ! -x "$dir/lua-$v/src/lua" ]; then
    echo "building Lua $v in $dir" >&2
    mkdir -p "$dir"
    curl -sSfL -o "$dir/lua-$v.tar.gz" "https://www.lua.org/ftp/lua-$v.tar.gz"
    echo "$sum  $dir/lua-$v.tar.gz" | sha256sum -c --quiet -
    tar xzf "$dir/lua-$v.tar.gz" -C "$dir"
    make -s -C "$dir/lua-$v" linux MYCFLAGS=-w AR="ar rc" >/dev/null
  fi
  echo "$PWD/$dir/lua-$v/src/lua"
}
LUA=$(find_lua)
export LUA ZD

rm -rf $O && mkdir -p $O
zidl() { "$LUA" "$ZD/tools/zidl/zidl.lua" "$ZD/examples/idl" "$@"; }
zidl check >/dev/null # stops here when the example has findings
zidl sizing two_apps >$O/sizing_two_apps.out
zidl sizing l2 >$O/sizing_l2.out
zidl sizing l3 >$O/sizing_l3.out
zidl layout PointCloud.columns >$O/layout.out
zidl cost PointCloud.columns points >$O/cost.out
zidl flow l2 lidar_driver/front/points >$O/flow_l2.out
zidl generate two_apps $O/gen
zidl facts two_apps >$O/facts.json
bash idl/mistakes.sh >$O/mistakes.out
bash idl/changes.sh >$O/changes.out
python3 idl/gen.py --inputs-hash >$O/inputs.sha256
echo "wrote $O; now run: python3 idl/gen.py"
