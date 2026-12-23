#!/usr/bin/env python3
"""Builds idl.html, the IDL from model to deployment, from the text in idl/content.html, the diagram in
idl/diagram.py, files of the zec_direct checkout (the spec tree and the programs in examples/idl, and zidl in
tools/zidl), and what zidl wrote to idl/out/. Styles and scripts are the guide's.

    python3 idl/gen.py           write idl.html
    python3 idl/gen.py --check   exit 1 when idl.html is not what the sources give
    python3 idl/gen.py --root    print the zec_direct checkout the page is cut from

idl/out/ is written by idl/run.sh, which runs zec_direct's zidl and needs Lua 5.4. The generator fails while
idl/out/ is older than the example, zidl, or the scripts that ran it: change them, run run.sh, then this.
"""
import argparse
import hashlib
import html
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DOCS = HERE.parent  # the documentation repository
OUT = DOCS / "idl.html"
GUIDE = DOCS / "guide"
sys.path[:0] = [str(HERE), str(GUIDE)]  # diagram.py here; diagrams.py of the guide

SITE = json.loads((GUIDE / "site.json").read_text())
REPO = SITE.get("repository", "").strip().rstrip("/")
REF = SITE.get("ref", "main").strip() or "main"
DOCS_REPO = SITE.get("docs_repository", "").strip().rstrip("/")
DOCS_REF = SITE.get("docs_ref", "main").strip() or "main"


class GenError(Exception):
    pass


def resolve_root():
    """The zec_direct checkout: $ZEC_DIRECT_ROOT, site.json's "source", or zec_direct next to zec_docs."""
    env = os.environ.get("ZEC_DIRECT_ROOT", "").strip()
    src = SITE.get("source", "").strip()
    for cand in ([pathlib.Path(env)] if env else []) + ([GUIDE / src] if src else []) + [DOCS.parent / "zec_direct"]:
        if (cand / "tools" / "zidl" / "zidl.lua").is_file():
            return cand.resolve()
    raise GenError("no zec_direct checkout: set ZEC_DIRECT_ROOT, or site.json's source")


ROOT = None


def root():
    global ROOT
    if ROOT is None:
        ROOT = resolve_root()
    return ROOT


def esc(text):
    return html.escape(text, quote=True)


def inputs_hash():
    """What run.sh read: zec_direct's example and zidl, and the scripts that ran it."""
    h = hashlib.sha256()
    files = []
    for top in ("examples/idl", "tools/zidl"):
        files += [(top, p) for p in sorted((root() / top).rglob("*"))]
    files += [("idl", HERE / name) for name in ("run.sh", "mistakes.sh", "changes.sh")]
    for top, p in files:
        rel = p.relative_to(root()) if top != "idl" else p.relative_to(DOCS)
        if p.is_dir() or any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue
        h.update(str(rel).encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


# ------------------------------------------------------------------ snippets

def href(path, first=None, last=None, docs=False):
    repo, ref = (DOCS_REPO, DOCS_REF) if docs else (REPO, REF)
    anchor = (f"#L{first}" + (f"-L{last}" if last and last != first else "")) if first else ""
    if not repo:  # no repository set: the file itself, next to the page
        target = DOCS / path if docs else root() / path
        return os.path.relpath(target, DOCS) + anchor
    return f"{repo}/blob/{ref}/{path}{anchor}"


def find(lines, pattern, start, path):
    rx = re.compile(re.sub(r"(?<=[^\s^]) +", " +", pattern))  # a space matches any run of spaces
    for i in range(start, len(lines)):
        if rx.search(lines[i]):
            return i
    raise GenError(f"{path}: pattern not found after line {start + 1}: {pattern!r}")


def block_end(lines, i, path):
    comment = "--" if path.endswith(".lua") else "//"
    depth, seen = 0, False
    for j in range(i, len(lines)):
        code = re.sub(r'"(\\.|[^"\\])*"', '""', lines[j])
        code = code.split(comment)[0]
        for ch in code:
            if ch == "{":
                depth, seen = depth + 1, True
            elif ch == "}":
                depth -= 1
        if seen and depth == 0:
            return j
    raise GenError(f"{path}: no end of the block that starts at line {i + 1}")


<<<<<<< Updated upstream
def cut(path, start=None, end=None, block=False, until=False, title=None):
    """A snippet of a file of this repository: all of it, the block that starts at `start`, or the
    lines from `start` to `end` (patterns; until=True stops before `end`)."""
    p = DOCS / path
=======
def cut(path, start=None, end=None, block=False, until=False, title=None, after=None, last=False, docs=False):
    """A snippet of a file of zec_direct, or of this repository (docs=True): all of it, the block that starts
    at `start`, or the lines from `start` to `end` (patterns; until=True stops before `end`), or to the end of
    the file (last=True). `start` is looked for after the line that matches `after`, when given."""
    p = (DOCS if docs else root()) / path
>>>>>>> Stashed changes
    if not p.is_file():
        raise GenError(f"missing file {path}" + ("" if docs else f" in {root()}"))
    lines = p.read_text().split("\n")
    if start is None:
        s, e = 0, len(lines) - 1
    else:
<<<<<<< Updated upstream
        s = find(lines, start, 0, path)
        e = block_end(lines, s, path) if block else find(lines, end, s + 1, path) if end else s
=======
        s = find(lines, start, find(lines, after, 0, path) + 1 if after else 0, path)
        e = (len(lines) - 1 if last else block_end(lines, s, path) if block
             else find(lines, end, s + 1, path) if end else s)
>>>>>>> Stashed changes
        if until:
            e -= 1
    while e > s and not lines[e].strip():
        e -= 1
    pad = min((len(l) - len(l.lstrip()) for l in lines[s:e + 1] if l.strip()), default=0)
    return {"t": title or path, "p": path, "s": s + 1, "e": e + 1, "u": href(path, s + 1, e + 1, docs),
            "c": "\n".join(l[pad:] for l in lines[s:e + 1])}


X = "examples/idl/"   # in zec_direct
Z = "tools/zidl/"     # in zec_direct
O = "idl/out/"        # in zec_docs: what zidl wrote
G = "idl/out/gen/"    # in zec_docs: what zidl generated for two_apps


def out(path, **more):
    return dict(path=path, docs=True, **more)


SNIPPETS = {
    # the example, one file per owner
    "lua:quantities": dict(path=X + "idl/common/quantities.lua"),
    "lua:model": dict(path=X + "idl/perception/model.lua"),
    "lua:model.pointcloud": dict(path=X + "idl/perception/model.lua", start=r'^model "Point" \{',
                                 end=r'^model "LidarStatus"', until=True,
                                 title="examples/idl/idl/perception/model.lua: Point and PointCloud"),
    "lua:repr": dict(path=X + "idl/perception/repr.lua"),
    "lua:repr.columns": dict(path=X + "idl/perception/repr.lua", start=r'^repr "PointCloud.columns"', block=True,
                             title="examples/idl/idl/perception/repr.lua: PointCloud.columns"),
    "lua:chassis": dict(path=X + "idl/chassis/chassis.lua"),
<<<<<<< Updated upstream
    "lua:driver": dict(path=X + "apps/lidar_driver/profiles.lua"),
    "lua:filter": dict(path=X + "apps/ground_filter/profiles.lua"),
    "lua:tracker": dict(path=X + "apps/object_tracker/profiles.lua"),
    "lua:recorder": dict(path=X + "apps/recorder/profiles.lua"),
=======
    "lua:driver": dict(path=X + "apps/lidar_driver/io.lua"),
    "lua:filter": dict(path=X + "apps/ground_filter/io.lua"),
    "lua:tracker": dict(path=X + "apps/object_tracker/io.lua"),
    "lua:recorder": dict(path=X + "apps/recorder/io.lua"),
    "lua:gateway": dict(path=X + "apps/chassis_gateway/io.lua"),
    "lua:transports": dict(path=X + "platform/transports.lua"),
>>>>>>> Stashed changes
    "lua:two_apps": dict(path=X + "deploy/two_apps.lua"),
    "lua:vehicle": dict(path=X + "deploy/vehicle.lua"),
    "lua:l2": dict(path=X + "deploy/l2.lua"),
    "lua:l3": dict(path=X + "deploy/l3.lua"),
<<<<<<< Updated upstream
    # the prototype's output
    "ir:point": dict(path="idl/out/ir.json", start=r'^  "perception.Point": \{', block=True,
                     title="IR: the record Point"),
    "ir:repr.points": dict(path="idl/out/ir.json", start=r'^    "points": \{', block=True,
                           title="IR: PointCloud.columns, the points"),
    "ir:ground_input": dict(path="idl/out/ir.json", start=r'^  "ground_input": \{', block=True,
                            title="IR: the profile ground_input"),
    "ir:two_apps": dict(path="idl/out/ir.json", start=r'^  "two_apps": \{', block=True,
                        title="IR: the deployment two_apps"),
    "out:sizing_two_apps": dict(path="idl/out/sizing_two_apps.out", title="sizing report: two_apps"),
    "out:sizing_l2": dict(path="idl/out/sizing_l2.out", title="sizing report: l2"),
    "out:sizing_l3": dict(path="idl/out/sizing_l3.out", title="sizing report: l3"),
    "out:layout": dict(path="idl/out/layout.out", title="layout report: PointCloud.columns"),
    "out:cost": dict(path="idl/out/cost.out", title="cost report: the readers of the points"),
    "out:flow": dict(path="idl/out/flow_l2.out", title="data flow report: /lidar_front/points in l2"),
    "out:mistakes": dict(path="idl/out/mistakes.out", title="what the front end and the checker say"),
    "out:changes": dict(path="idl/out/changes.out", title="changes and their impact"),
    "gen:topics": dict(path="idl/out/gen/two_apps_topics.hpp", title="generated: the Config of the topic"),
    "gen:topic": dict(path="idl/out/gen/two_apps_topics.hpp", start=r"^// /lidar_front/points:",
                      end=r"^\};$", title="generated: LidarFrontPoints"),
    "gen:views": dict(path="idl/out/gen/two_apps_views.hpp", title="generated: the views"),
    "gen:view.ground": dict(path="idl/out/gen/two_apps_views.hpp", start=r"^// ground_input ·", end=r"^\};$",
                            title="generated: GroundInput"),
    "gen:view.writers": dict(path="idl/out/gen/two_apps_views.hpp", start=r"^// scan_writer ·",
                             end=r"^// ground_input ·", until=True, title="generated: ScanWriter and HealthWriter"),
    # how applications would use what is generated: hand-written
    "sketch:driver": dict(path="idl/sketch/lidar_driver.cpp", title="sketch: lidar_driver"),
    "sketch:filter": dict(path="idl/sketch/ground_filter.cpp", title="sketch: ground_filter"),
=======
    # the tool, and how a build runs it
    "zidl:main": dict(path=Z + "zidl.lua", title="tools/zidl/zidl.lua: the whole command line"),
    "zidl:sandbox": dict(path=Z + "dsl.lua", start=r"^  run_file = function\(file\)", end=r"^  end$",
                         title="tools/zidl/dsl.lua: each file in a sandbox of its own"),
    "zidl:cmake": dict(path="cmake/zidl.cmake", start=r"^function\(zc_idl_generate target\)", end=r"^endfunction\(\)",
                       title="cmake/zidl.cmake: zc_idl_generate()"),
    "cmake:two_apps": dict(path="CMakeLists.txt", start=r"zc_idl_generate\(idl_two_apps",
                           end=r"set_tests_properties\(idl_two_apps", title="CMakeLists.txt: two_apps, its programs, their test"),
    # what the tool wrote
    "out:sizing_two_apps": out(O + "sizing_two_apps.out", title="sizing report: two_apps"),
    "out:sizing_l2": out(O + "sizing_l2.out", title="sizing report: l2"),
    "out:sizing_l3": out(O + "sizing_l3.out", title="sizing report: l3"),
    "out:layout": out(O + "layout.out", title="layout report: PointCloud.columns"),
    "out:cost": out(O + "cost.out", title="cost report: the readers of the points"),
    "out:flow": out(O + "flow_l2.out", title="data flow report: lidar_driver/front/points in l2"),
    "out:mistakes": out(O + "mistakes.out", title="what zidl says about mistakes"),
    "out:mistake.seal": out(O + "mistakes.out", start=r"^== the ASIL B filter reads the QM driver in place",
                            end=r"^ +apps/ground_filter/io\.lua:", title="the checker: in place without a seal"),
    "out:changes": out(O + "changes.out", title="changes and their impact"),
    "out:change.join": out(O + "changes.out", start=r"^== a lane detector joins",
                           end=r"^== the integrator sends", until=True, title="changes: a subscriber joins in a free slot"),
    "out:change.log": out(O + "changes.out", start=r"^== the integrator sends the vehicle's scans",
                          end=r"^== the model gains", until=True, title="changes: a channel for the logger"),
    "out:change.seal": out(O + "changes.out", start=r"^== the integrator seals the points channel", last=True,
                           title="changes: the channel is sealed, then the filter reads in place"),
    "gen:channels": out(G + "channels.hpp", title="generated: channels.hpp of two_apps"),
    "gen:channel": out(G + "channels.hpp", start=r"^// lidar_driver/front/points:", end=r"^\};$",
                       title="generated: LidarDriverFrontPoints"),
    "gen:log": out(G + "channels.hpp", start=r"^// log:lidar_driver/front/points:", end=r"^\};$",
                   title="generated: the placeholder channel to the data logger"),
    "gen:reader": out(G + "ground_filter/io.hpp", start=r"^// How ground_input subscribes", end=r"^\};$",
                      title="generated: GroundInputSetup, how ground_input takes and checks a scan"),
    "gen:view.ground": out(G + "ground_filter/io.hpp", start=r"^// ground_input ·", end=r"^\};$",
                           title="generated: GroundInput"),
    "gen:view.writers": out(G + "lidar_driver/io.hpp", start=r"^// scan_writer ·", end=r"^\};$",
                            title="generated: ScanWriter"),
    "gen:io.driver": out(G + "lidar_driver/io.hpp", start=r"^// What lidar_driver publishes and subscribes to in",
                         end=r"^\};$", title="generated: lidar_driver::Io"),
    "gen:io.filter": out(G + "ground_filter/io.hpp", start=r"^// What ground_filter publishes and subscribes to in",
                         end=r"^\};$", title="generated: ground_filter::Io"),
    "gen:models": out(G + "models.hpp", title="generated: every model in plain C"),
    "gen:model.status": out(G + "models.hpp", start=r"^struct LidarStatus \{",
                            end=r"^ +offsetof\(LidarStatus, temperature\)", title="generated: LidarStatus in plain C"),
    "gen:model.pointcloud": out(G + "models.hpp", start=r"^struct PointCloud \{",
                                end=r"^ +offsetof\(PointCloud, stamp\)", title="generated: PointCloud in plain C"),
    # the applications, which ctest builds and runs
    "program:driver": dict(path=X + "apps/lidar_driver/lidar_driver.cpp"),
    "program:filter": dict(path=X + "apps/ground_filter/ground_filter.cpp"),
    "program:estimate": dict(path=X + "apps/ground_filter/ground_filter.cpp",
                             start=r"^GroundEstimate estimate_ground", block=True,
                             title="examples/idl/apps/ground_filter/ground_filter.cpp: estimate_ground()"),
>>>>>>> Stashed changes
}


def snippet(sid, cache={}):
    if sid not in SNIPPETS:
        raise GenError(f"unknown snippet {sid}")
    if sid not in cache:
        spec = dict(SNIPPETS[sid])
        cache[sid] = cut(spec.pop("path"), **spec)
    return cache[sid]


# ------------------------------------------------------------------ page

def values():
    return json.loads((HERE / "out" / "facts.json").read_text())


def fill_values(text, vals, where):
    def sub(m):
        if m.group(1) not in vals:
            raise GenError(f"{where}: unknown value {m.group(1)}")
        return esc(vals[m.group(1)])

    return re.sub(r"\{\{V:(\w+)\}\}", sub, text)


def diagram_html(name):
    return (
        f'<div class="diagram-pair" data-uc="{name}">'
        '<figure class="diagram block"><figcaption>Block diagram <span class="hint">click a block or an arrow</span>'
        '</figcaption><div class="svg-host"></div></figure>'
        '<figure class="diagram seq"><figcaption>What is configured when <span class="hint">click a step, or use ◀ ▶'
        '</span><span class="seq-ctl"><button class="prev" title="previous step">◀</button><span class="pos"></span>'
        '<button class="next" title="next step">▶</button><button class="play" title="play">▷</button></span>'
        '</figcaption><div class="svg-host"></div></figure>'
        '<aside class="details"><p class="mute">Select a block, an arrow or a step: what it configures, when, '
        "and the file it is written in appear here.</p></aside></div>"
    )


def check_diagram(name, model, vals, used):
    blocks, seq = model["blocks"], model["seq"]
    ids = {b["id"] for b in blocks["blocks"]} | {g["id"] for g in blocks.get("groups", [])}
    arrows = {a["id"] for a in blocks.get("arrows", [])}
    parts = {p["id"] for p in seq["parts"]}
    if len(ids | arrows) != len(blocks["blocks"]) + len(blocks.get("groups", [])) + len(arrows):
        raise GenError(f"diagram {name}: an id is used twice")
    for a in blocks.get("arrows", []):
        for end in (a["from"], a["to"]):
            if end not in ids:
                raise GenError(f"diagram {name}: arrow {a['id']} to unknown block {end}")
    items = blocks["blocks"] + blocks.get("arrows", []) + blocks.get("groups", []) + seq["steps"]
    for k, item in enumerate(items):
        where = f"diagram {name}: {item.get('id') or item['t']}"
        item["d"] = fill_values(item.get("d", ""), vals, where)
        for key in ("label", "sub", "t"):
            if key in item:
                item[key] = html.unescape(fill_values(item[key], vals, where))
        for sid in item.get("code", []):
            snippet(sid)
            used.add(sid)
    for k, st in enumerate(seq["steps"]):
        for end in [st.get("from"), st.get("to")] + st.get("over", []):
            if end is not None and end not in parts:
                raise GenError(f"diagram {name}: step {k + 1} names unknown participant {end}")
        for b in st.get("hl", []):
            if b not in ids and b not in arrows:
                raise GenError(f"diagram {name}: step {k + 1} highlights unknown element {b}")


def nav(body):
    out, open_sub = ["<ul>"], False
    for m in re.finditer(r'<section id="([\w-]+)"(?: data-nav="([^"]*)")?>\s*<h[12]>(.*?)</h[12]>'
                         r'|<h3 id="([\w-]+)">(.*?)</h3>', body, re.S):
        if m.group(1):
            if open_sub:
                out.append("</ul></li>")
            out.append(f'<li><a href="#{m.group(1)}">{m.group(2) or m.group(3)}</a><ul>')
            open_sub = True
        else:
            out.append(f'<li><a href="#{m.group(4)}">{m.group(5)}</a></li>')
    if open_sub:
        out.append("</ul></li>")
    out.append("</ul>")
    return re.sub(r"<ul></ul>", "", "\n".join(out))


def build():
    stamp = (HERE / "out" / "inputs.sha256").read_text().strip() if (HERE / "out" / "inputs.sha256").exists() else ""
    if stamp != inputs_hash():
        raise GenError("idl/out is older than zec_direct's examples/idl or tools/zidl, or than the scripts "
                       "that ran it: run idl/run.sh (it needs Lua 5.4), then this again")
    import diagram  # noqa: E402  (idl/diagram.py)

    vals, used = values(), set()
    check_diagram("two_apps", diagram.TWO_APPS, vals, used)

    def placeholder(m):
        kind, _, arg = m.group(1).partition(":")
        if kind == "CODE":
            snippet(arg)
            used.add(arg)
            return f'<div class="codeblock" data-snip="{esc(arg)}"></div>'
        if kind == "SNIP":
            sid, _, label = arg.partition("|")
            s = snippet(sid)
            used.add(sid)
            return (f'<a class="snip" href="{esc(s["u"])}" target="_blank" rel="noopener" data-snip="{esc(sid)}" '
                    f'data-title="{esc(s["t"])}">{label}</a>')
        if kind == "V":
            if arg not in vals:
                raise GenError(f"content.html: unknown value {arg}")
            return esc(vals[arg])
        if kind == "DIAGRAM":
            return diagram_html(arg)
        if kind == "LEGEND":
            return diagram.LEGEND
        raise GenError(f"content.html: unknown placeholder {m.group(0)}")

    body = re.sub(r"\{\{([A-Z]+(?::[^}]*)?)\}\}", placeholder, (HERE / "content.html").read_text())
    unused = sorted(set(SNIPPETS) - used)
    if unused:
        raise GenError(f"snippets defined but not used: {unused}")
    data = {"snippets": {k: snippet(k) for k in sorted(used)},
            "diagrams": {"two_apps": diagram.TWO_APPS},
            "source": {"repository": REPO, "ref": REF}}
    page = (HERE / "page.html").read_text()
    fields = {"CSS": (GUIDE / "guide.css").read_text(), "JS": (GUIDE / "guide.js").read_text(), "NAV": nav(body),
              "BODY": body,
              "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda m: fields[m.group(1)], page), len(used)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="do not write; exit 1 when idl.html is stale")
    ap.add_argument("--inputs-hash", action="store_true", help="print the hash run.sh records in idl/out")
    ap.add_argument("--root", action="store_true", help="print the zec_direct checkout")
    args = ap.parse_args(argv)
    try:
        if args.root:
            print(root())
            return 0
        if args.inputs_hash:
            print(inputs_hash())
            return 0
    except GenError as e:
        print(f"gen.py: {e}", file=sys.stderr)
        return 2
    try:
        page, n_snippets = build()
    except GenError as e:
        print(f"gen.py: {e}", file=sys.stderr)
        return 2
    if args.check:
        if not OUT.exists() or OUT.read_text() != page:
            print("idl.html is not current: run python3 idl/gen.py", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(page)
    print(f"wrote {OUT} ({len(page.encode()):,} bytes, {n_snippets} snippets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
