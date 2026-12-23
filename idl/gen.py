#!/usr/bin/env python3
"""Builds idl.html, the draft of the IDL chain, from the text in idl/content.html, the diagram in
idl/diagram.py, code cut from the example in idl/example/, sketches in idl/sketch/, and what the
prototype wrote to idl/out/. Styles and scripts are the guide's.

    python3 idl/gen.py           write idl.html
    python3 idl/gen.py --check   exit 1 when idl.html is not what the sources give

idl/out/ is written by idl/prototype/run.sh, which needs Lua 5.4. The generator fails while it is
older than the example or the prototype: change a spec, run run.sh, then this.
"""
import argparse
import hashlib
import html
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DOCS = HERE.parent  # the documentation repository
OUT = DOCS / "idl.html"
GUIDE = DOCS / "guide"
sys.path[:0] = [str(HERE), str(GUIDE)]  # diagram.py here; diagrams.py of the guide

SITE = json.loads((GUIDE / "site.json").read_text())
REPO = SITE.get("docs_repository", "").strip().rstrip("/")
REF = SITE.get("docs_ref", "main").strip() or "main"


class GenError(Exception):
    pass


def esc(text):
    return html.escape(text, quote=True)


def inputs_hash():
    """What run.sh read: every file of the example and of the prototype."""
    h = hashlib.sha256()
    for top in ("example", "prototype"):
        for p in sorted((HERE / top).rglob("*")):
            rel = p.relative_to(HERE)
            if p.is_dir() or any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
                continue
            h.update(str(rel).encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


# ------------------------------------------------------------------ snippets

def href(path, first=None, last=None):
    if not REPO:
        return path  # no repository set: the file next to the page
    anchor = f"#L{first}" + (f"-L{last}" if last and last != first else "") if first else ""
    return f"{REPO}/blob/{REF}/{path}{anchor}"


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


def cut(path, start=None, end=None, block=False, until=False, title=None, after=None):
    """A snippet of a file of this repository: all of it, the block that starts at `start`, or the
    lines from `start` to `end` (patterns; until=True stops before `end`). `start` is looked for
    after the line that matches `after`, when given."""
    p = DOCS / path
    if not p.is_file():
        raise GenError(f"missing file {path}")
    lines = p.read_text().split("\n")
    if start is None:
        s, e = 0, len(lines) - 1
    else:
        s = find(lines, start, find(lines, after, 0, path) + 1 if after else 0, path)
        e = block_end(lines, s, path) if block else find(lines, end, s + 1, path) if end else s
        if until:
            e -= 1
    while e > s and not lines[e].strip():
        e -= 1
    pad = min((len(l) - len(l.lstrip()) for l in lines[s:e + 1] if l.strip()), default=0)
    return {"t": title or path, "p": path, "s": s + 1, "e": e + 1, "u": href(path, s + 1, e + 1),
            "c": "\n".join(l[pad:] for l in lines[s:e + 1])}


X = "idl/example/"
SNIPPETS = {
    # the example, one file per owner
    "lua:quantities": dict(path=X + "idl/common/quantities.lua"),
    "lua:model": dict(path=X + "idl/perception/model.lua"),
    "lua:model.pointcloud": dict(path=X + "idl/perception/model.lua", start=r'^record "Point" \{', end=r"^\}$",
                                 title="idl/perception/model.lua: Point and PointCloud"),
    "lua:repr": dict(path=X + "idl/perception/repr.lua"),
    "lua:repr.columns": dict(path=X + "idl/perception/repr.lua", start=r'^repr "PointCloud.columns"', block=True,
                             title="idl/perception/repr.lua: PointCloud.columns"),
    "lua:lidar": dict(path=X + "idl/perception/lidar.lua"),
    "lua:chassis": dict(path=X + "idl/chassis/chassis.lua"),
    "lua:driver": dict(path=X + "apps/lidar_driver/io.lua"),
    "lua:filter": dict(path=X + "apps/ground_filter/io.lua"),
    "lua:tracker": dict(path=X + "apps/object_tracker/io.lua"),
    "lua:recorder": dict(path=X + "apps/recorder/io.lua"),
    "lua:transports": dict(path=X + "platform/transports.lua"),
    "lua:two_apps": dict(path=X + "deploy/two_apps.lua"),
    "lua:vehicle": dict(path=X + "deploy/vehicle.lua"),
    "lua:l2": dict(path=X + "deploy/l2.lua"),
    "lua:l3": dict(path=X + "deploy/l3.lua"),
    # the prototype's output
    "ir:point": dict(path="idl/out/ir.json", start=r'^  "perception.Point": \{', block=True,
                     title="IR: the record Point"),
    "ir:repr.points": dict(path="idl/out/ir.json", start=r'^    "points": \{', block=True,
                           after=r'^  "perception.PointCloud.columns": \{', title="IR: PointCloud.columns, the points"),
    "ir:ground_input": dict(path="idl/out/ir.json", start=r'^  "ground_input": \{', block=True,
                            title="IR: the subscriber ground_input"),
    "ir:two_apps": dict(path="idl/out/ir.json", start=r'^  "two_apps": \{', block=True,
                        title="IR: the deployment two_apps"),
    "out:sizing_two_apps": dict(path="idl/out/sizing_two_apps.out", title="sizing report: two_apps"),
    "out:sizing_l2": dict(path="idl/out/sizing_l2.out", title="sizing report: l2"),
    "out:sizing_l3": dict(path="idl/out/sizing_l3.out", title="sizing report: l3"),
    "out:layout": dict(path="idl/out/layout.out", title="layout report: PointCloud.columns"),
    "out:cost": dict(path="idl/out/cost.out", title="cost report: the readers of the points"),
    "out:flow": dict(path="idl/out/flow_l2.out", title="data flow report: /lidar_front/points in l2"),
    "out:mistakes": dict(path="idl/out/mistakes.out", title="what the front end and the checker say"),
    "out:mistake.seal": dict(path="idl/out/mistakes.out", start=r"^== the ASIL B filter reads the QM driver in place",
                             end=r"^ +deploy/two_apps\.lua:", title="the checker: in place without a seal"),
    "out:changes": dict(path="idl/out/changes.out", title="changes and their impact"),
    "out:change.seal": dict(path="idl/out/changes.out", start=r"^== the integrator moves the topic to the sealed",
                            end=r"^ +rebuild +ground_filter; the Config is unchanged$",
                            title="changes: the topic is sealed, then the filter reads in place"),
    "out:change.join": dict(path="idl/out/changes.out", start=r"^== a lane detector joins",
                            end=r"^== the model gains", until=True, title="changes: a subscriber joins in a free slot"),
    "gen:topics": dict(path="idl/out/gen/two_apps_topics.hpp", title="generated: the Config of the topic"),
    "gen:topic": dict(path="idl/out/gen/two_apps_topics.hpp", start=r"^// /lidar_front/points:",
                      end=r"^\};$", title="generated: LidarFrontPoints"),
    "gen:reader": dict(path="idl/out/gen/two_apps_topics.hpp", start=r"^// ground_filter reads /lidar_front/points",
                       end=r"^\};$", title="generated: the ground filter's reader options"),
    "gen:views": dict(path="idl/out/gen/two_apps_views.hpp", title="generated: the views"),
    "gen:view.ground": dict(path="idl/out/gen/two_apps_views.hpp", start=r"^// ground_input ·", end=r"^\};$",
                            title="generated: GroundInput"),
    "gen:view.writers": dict(path="idl/out/gen/two_apps_views.hpp", start=r"^// scan_writer ·",
                             end=r"^// ground_input ·", until=True, title="generated: ScanWriter"),
    # how applications would use what is generated: hand-written
    "sketch:driver": dict(path="idl/sketch/lidar_driver.cpp", title="sketch: lidar_driver"),
    "sketch:filter": dict(path="idl/sketch/ground_filter.cpp", title="sketch: ground_filter"),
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
    return json.loads((HERE / "out" / "values.json").read_text())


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
        raise GenError("idl/out is older than idl/example or idl/prototype: run idl/prototype/run.sh "
                       "(it needs Lua 5.4), then this again")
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
    args = ap.parse_args(argv)
    if args.inputs_hash:
        print(inputs_hash())
        return 0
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
