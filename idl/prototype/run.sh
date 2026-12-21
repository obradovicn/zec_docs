#!/bin/bash
# Evaluates the example with the prototype and writes everything idl.html quotes to idl/out/.
# Needs Lua 5.4: $LUA, lua5.4 on the PATH, or else a copy built from source in idl/prototype/.lua/.
# Afterwards regenerate the page: python3 idl/gen.py
set -euo pipefail
cd "$(dirname "$0")/../.."
P=idl/prototype
E=idl/example
O=idl/out

find_lua() {
  if [ -n "${LUA:-}" ]; then echo "$LUA"; return; fi
  local c path
  for c in lua5.4 lua54 lua; do
    path=$(type -P "$c") || continue # programs only, not shell functions
    if "$path" -v 2>&1 | grep -q '^Lua 5\.4'; then echo "$path"; return; fi
  done
  local v=5.4.7 sum=9fbf5e28ef86c69858f6d3d34eccc32e911c1a28b4120ff3e84aaa70cfbf1e30 dir=$P/.lua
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
export LUA

mkdir -p $O/gen
# shellcheck disable=SC2046  # one argument per spec file
"$LUA" $P/eval.lua $E $(cat $P/files.txt) | python3 -m json.tool --sort-keys --indent 1 --no-ensure-ascii > $O/ir.json
python3 $P/check.py $O/ir.json >/dev/null # stops here when the example has findings

report() { python3 $P/check.py $O/ir.json "$@"; }
report --report sizing --deploy two_apps >$O/sizing_two_apps.out
report --report sizing --deploy l2 >$O/sizing_l2.out
report --report sizing --deploy l3 >$O/sizing_l3.out
report --report layout >$O/layout.out
report --report cost >$O/cost.out
report --report flow --deploy l2 >$O/flow_l2.out
report --report config --deploy two_apps >$O/gen/two_apps_topics.hpp
report --report views --deploy two_apps >$O/gen/two_apps_views.hpp
report --report values --deploy two_apps >$O/values.json
bash $P/mistakes.sh >$O/mistakes.out
bash $P/changes.sh >$O/changes.out
python3 idl/gen.py --inputs-hash >$O/inputs.sha256
echo "wrote $O; now run: python3 idl/gen.py"
