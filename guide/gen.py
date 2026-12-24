#!/usr/bin/env python3
"""Builds index.html, the documentation of zec_direct, from the sources.

    python3 guide/gen.py           write index.html
    python3 guide/gen.py --check   exit 1 when index.html is not what the sources give

Every code snippet is cut from the sources at build time, with its file and line range, and every
public declaration of the headers must have an entry in api.py (cxxscan.py finds them): the build
fails when the code and the documentation disagree. Source links point to the repository set in
site.json, or to the local checkout when it is empty.
"""

import argparse
import html
import json
import pathlib
import re
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
DOCS = HERE.parent  # the documentation repository: index.html, src/, guide/
OUT = DOCS / "index.html"
sys.path.insert(0, str(HERE))

import api  # noqa: E402
import comparison  # noqa: E402
import cxxscan  # noqa: E402
import usecases  # noqa: E402

SITE = json.loads((HERE / "site.json").read_text())
REPO = SITE.get("repository", "").strip().rstrip("/")
REF = SITE.get("ref", "main").strip() or "main"

# ROOT is the checkout of zec_direct the documentation is cut from. It is not tied to where this
# generator lives: --source or $ZEC_DIRECT_ROOT (relative to the working directory), "source" in
# site.json (relative to site.json), or ../zec_direct next to the documentation repository.
ROOT = DOCS.parent / "zec_direct"


def resolve_root(cli=None):
    import os

    given = cli or os.environ.get("ZEC_DIRECT_ROOT")
    if given:
        return pathlib.Path(given).expanduser().resolve()
    if SITE.get("source"):
        return (HERE / pathlib.Path(SITE["source"]).expanduser()).resolve()
    return ROOT


class GenError(Exception):
    pass


def esc(text):
    return html.escape(text, quote=True)


# ------------------------------------------------------------------ sources and links

_sources = {}


def source(path):
    if path not in _sources:
        p = ROOT / path
        if not p.is_file():
            raise GenError(f"missing source file {path}")
        _sources[path] = p.read_text().split("\n")
    return _sources[path]


def href(path, first=None, last=None):
    if not REPO:
        return ROOT.as_uri() + "/" + path  # no repository set: the local checkout
    anchor = ""
    if first:
        anchor = f"#L{first}" + (f"-L{last}" if last and last != first else "")
    return f"{REPO}/blob/{REF}/{path}{anchor}"


def src_link(path, first=None, last=None, label=None):
    if label is None:
        short = path.replace("include/zc/", "")
        label = short + (f":{first}" if first else "")
    return f'<a class="src" href="{esc(href(path, first, last))}" target="_blank" rel="noopener">{esc(label)}</a>'


def find(lines, pattern, start=0, path="?"):
    # Columns are aligned by clang-format: a space in a pattern matches any run of spaces.
    rx = re.compile(re.sub(r"(?<=[^\s^]) +", " +", pattern))
    for i in range(start, len(lines)):
        if rx.search(lines[i]):
            return i
    raise GenError(f"{path}: pattern not found after line {start + 1}: {pattern!r}")


def block_end(lines, i, path="?"):
    depth, seen = 0, False
    for j in range(i, len(lines)):
        code = re.sub(r'"(\\.|[^"\\])*"', '""', lines[j])
        code = re.sub(r"'(\\.|[^'\\])'", "''", code)
        code = re.sub(r"//.*", "", code)
        for ch in code:
            if ch == "{":
                depth, seen = depth + 1, True
            elif ch == "}":
                depth -= 1
        if seen and depth == 0:
            return j
    raise GenError(f"{path}: no block end after line {i + 1}")


def comments_above(lines, i):
    while i > 0 and lines[i - 1].strip().startswith("//"):
        i -= 1
    return i


def dedent(text_lines):
    pad = min((len(l) - len(l.lstrip())
              for l in text_lines if l.strip()), default=0)
    return [l[pad:] for l in text_lines]


SNIPPETS = {}


def snip(
    sid,
    path,
    start=None,
    end=None,
    *,
    title=None,
    block=False,
    comments=False,
    until=False,
    whole=False,
    plus=0,
):
    """Cuts lines out of a source file. start/end are patterns; block=True runs to the matching
    brace; until=True stops before `end`; comments=True includes the comment lines above."""
    if sid in SNIPPETS:
        return sid
    lines = source(path)
    if whole or start is None:
        s, e = 0, len(lines) - 1
        while e > 0 and not lines[e].strip():
            e -= 1
    else:
        i = find(lines, start, 0, path)
        s = comments_above(lines, i) if comments else i
        if block:
            e = block_end(lines, find(lines, end, i, path) if end else i, path)
        elif end is not None:
            e = find(lines, end, i + 1, path)
            if until:
                e -= 1
        else:
            e = i
        e += plus
    text = "\n".join(dedent(lines[s: e + 1]))
    SNIPPETS[sid] = {
        "t": title or path.split("/")[-1],
        "p": path,
        "s": s + 1,
        "e": e + 1,
        "u": href(path, s + 1, e + 1),
        "c": text,
    }
    return sid


# ------------------------------------------------------------------ tests

_tests = None


def tests():
    global _tests
    if _tests is None:
        _tests = {}
        for p in sorted((ROOT / "tests").rglob("*.cpp")):
            rel = str(p.relative_to(ROOT))
            for k, line in enumerate(p.read_text().split("\n")):
                m = re.match(r"ZT_TEST\((\w+)\)", line)
                if m:
                    _tests[m.group(1)] = (rel, k)
    return _tests


def test_snip(name):
    if name not in tests():
        raise GenError(f"unknown test {name}")
    path, k = tests()[name]
    lines = source(path)
    sid = "test:" + name
    if sid not in SNIPPETS:
        e = block_end(lines, k, path)
        SNIPPETS[sid] = {
            "t": "test " + name,
            "p": path,
            "s": k + 1,
            "e": e + 1,
            "u": href(path, k + 1, e + 1),
            "c": "\n".join(lines[k: e + 1]),
        }
    return sid


def test_link(name):
    path, k = tests()[name] if name in tests() else (None, None)
    if path is None:
        raise GenError(f"unknown test {name}")
    return (
        f'<a class="test" href="{esc(href(path, k + 1))}" target="_blank" rel="noopener" '
        f'data-snip="{esc(test_snip(name))}"><code>{esc(name)}</code></a>'
    )


def proof_item(test):
    """A test name, or (name, note) where the note says what the test does and does not show."""
    name, note = test if isinstance(test, tuple) else (test, "")
    return f"<li>{test_link(name)}{f' <span class=mute>{note}</span>' if note else ''}</li>"


# ------------------------------------------------------------------ API reference


def scan_public():
    out = []
    for rel in api.PUBLIC_HEADERS:
        path = "include/zc/" + rel
        for s in cxxscan.scan(path, (ROOT / path).read_text()):
            if not s.public or s.flags & {"deleted", "defaulted"}:
                continue
            if any(
                s.qualname == c or s.qualname.startswith(c + "::")
                for c in api.INTERNAL_CLASSES
            ):
                continue
            out.append(s)
    return out


def anchor(qualname):
    short = qualname.replace("zc::direct::posix::", "posix::").replace(
        "zc::direct::", ""
    )
    short = short.replace("zc::", "")
    ops = {
        "operator bool": "operator-bool",
        "operator->": "operator-arrow",
        "operator*": "operator-star",
        "operator[]": "operator-index",
        "operator=": "operator-assign",
        "operator()": "operator-call",
    }
    for k, v in ops.items():
        short = short.replace(k, v)
    return "api-" + re.sub(
        r"[^A-Za-z0-9_-]+", "-", short.replace("::", "-").replace("~", "dtor-")
    )


def short_name(qualname):
    return qualname.replace("zc::direct::posix::", "posix::").replace(
        "zc::direct::", ""
    ).replace("zc::idl::", "idl::")


def strip_body(text):
    """A function declaration without its constructor initializers or body."""
    depth, started = 0, False
    for i, ch in enumerate(text):
        if ch == "(":
            depth, started = depth + 1, True
        elif ch == ")":
            depth -= 1
            if started and depth == 0:
                m = re.search(r"\s*((?<!:):(?!:)|\{)", text[i + 1:])
                return text[: i + 1 + m.start()].rstrip() if m else text
    return text


def declaration(sym):
    lines = source(sym.path)
    text = lines[sym.first - 1: sym.last]
    if sym.kind in ("class", "struct", "enum"):
        last = text[-1].rstrip()
        if last.endswith("{"):
            text[-1] = last[:-1].rstrip()
    text = "\n".join(l for l in dedent(text) if l.strip())
    if sym.kind in ("function", "constructor", "destructor"):
        text = strip_body(text)
    return text


class Api:
    def __init__(self):
        self.symbols = scan_public()
        # (unit, entry, target qualname, member doc or None, bound symbols)
        self.items = []
        self.by_qualname = {}
        self.overloads = {
            (e["sym"], e["match"]) for u in api.UNITS for e in u[4] if e["match"]
        }
        errors = []
        bound = set()

        for unit_id, title, header, intro, entries in api.UNITS:
            for e in entries:
                targets = [(e["sym"], e["match"], None)]
                for m in e["members"]:
                    names = m[0] if isinstance(m[0], list) else [m[0]]
                    match = m[2] if len(m) > 2 else None
                    for n in names:
                        targets.append((f"{e['sym']}::{n}", match, m))
                for v in e["values"]:
                    targets.append((f"{e['sym']}::{v}", None, ("value", v)))
                for target, match, member in targets:
                    syms = [
                        s
                        for s in self.symbols
                        if s.qualname == target
                        and (match is None or match in s.params.replace(" ", ""))
                    ]
                    if not syms:
                        errors.append(
                            f"documented but not declared: {target}"
                            + (f" (match {match!r})" if match else "")
                        )
                    for s in syms:
                        bound.add(id(s))
                    self.by_qualname.setdefault(target, syms)

        for s in self.symbols:
            if id(s) not in bound:
                errors.append(
                    f"undocumented public declaration: {s.qualname} ({s.kind}) at "
                    f"{s.path}:{s.line}"
                )
        if errors:
            raise GenError(
                "API reference and headers disagree:\n  " + "\n  ".join(errors)
            )

    def link(self, qualname, label=None):
        """qualname, or qualname#match for one overload of a free function."""
        qualname = qualname.replace("zd::", api.D).replace("zp::", api.P).replace("zi::", api.I)
        base, _, match = qualname.partition("#")
        if base not in self.by_qualname:
            raise GenError(f"link to an undocumented symbol {base}")
        if match and (base, match) not in self.overloads:
            raise GenError(f"link to an unknown overload {qualname}")
        if not match and any(b == base for b, _ in self.overloads):
            raise GenError(
                f"link to an overloaded function needs #match: {qualname}")
        target = anchor(base) + (f"-{match}" if match else "")
        return f'<a class="api-ref" href="#{esc(target)}"><code>{esc(label or short_name(base))}</code></a>'

    def expand(self, text):
        """Replaces {{API:qualname}} and {{API:qualname|label}} by links into the reference."""
        return re.sub(
            r"\{\{API:([^}|]+)(?:\|([^}]+))?\}\}",
            lambda m: self.link(m.group(1), m.group(2)),
            text,
        )

    def decl_snip(self, qualname):
        """A snippet with the declaration(s) of a documented symbol, for diagrams."""
        qualname = (
            qualname.replace("zd::", api.D).replace(
                "zp::", api.P).replace("zi::", api.I).partition("#")[0]
        )
        syms = self.by_qualname.get(qualname)
        if not syms:
            raise GenError(f"no declaration for {qualname}")
        sid = "api:" + qualname
        if sid not in SNIPPETS:
            s0 = syms[0]
            lines = source(s0.path)
            first = comments_above(lines, s0.first - 1) + 1
            last = max(s.last for s in syms if s.path == s0.path)
            if len(syms) == 1 and (
                s0.kind in ("class", "struct", "enum")
                or (
                    s0.kind in ("function", "constructor", "destructor")
                    and "body" in s0.flags
                )
            ):
                last = block_end(lines, s0.last - 1, s0.path) + 1
            if last - first > 40:
                last = s0.last
            text = "\n".join(dedent(lines[first - 1: last]))
            SNIPPETS[sid] = {
                "t": short_name(qualname),
                "p": s0.path,
                "s": first,
                "e": last,
                "u": href(s0.path, first, last),
                "c": text,
                "r": anchor(qualname),
            }
        return sid


KIND_LABEL = {
    "class": "class",
    "struct": "struct",
    "enum": "enum",
    "function": "function",
    "constructor": "constructor",
    "destructor": "destructor",
    "variable": "constant",
    "alias": "type",
    "enumerator": "value",
}


def render_api(A, used_in):
    out = [
        '<section id="api"><h2>API reference</h2>',
        "<p>Every public declaration of the headers, grouped by what it is for. Each entry links to its "
        "declaration; the generator fails when a public declaration has no entry here. Type in the search box "
        "above to filter. Namespaces: <code>zc::direct</code>, and <code>zc::direct::posix</code> for the "
        "process rendezvous and the memfd helpers.</p>",
    ]
    out.append(
        '<div class="unit-index">'
        + "".join(f'<a href="#api-unit-{u}">{esc(t)}</a>' for u, t, *_ in api.UNITS)
        + "</div>"
    )

    for unit_id, title, header, intro, entries in api.UNITS:
        out.append(
            f'<div class="api-unit" id="api-unit-{unit_id}"><h3>{esc(title)} '
            f'<span class="hdr">{esc(header)}</span></h3>{intro}'
        )
        for e in entries:
            q = e["sym"]
            syms = A.by_qualname[q]
            s0 = syms[0]
            name = e["title"] or short_name(q)
            uid = anchor(q) + ("" if not e["match"] else "-" + e["match"])
            search = " ".join(
                [name, short_name(q), re.sub("<[^>]+>", "", e["desc"])]
            ).lower()
            decls = "\n".join(dict.fromkeys(declaration(s) for s in syms))
            links = " ".join(src_link(s.path, s.line) for s in syms[:3])
            uses = used_in.get(
                q + ("#" + e["match"] if e["match"] else ""), [])
            out.append(
                f'<article class="api-entry" id="{esc(uid)}" data-search="{esc(search)}">'
                f'<header><span class="kind k-{s0.kind}">{KIND_LABEL[s0.kind]}</span>'
                f"<h4>{esc(name)}</h4>{links}</header>"
                f'<pre class="code decl">{esc(decls)}</pre><div class="desc">{e["desc"]}</div>'
            )
            if e["values"]:
                out.append(
                    '<table class="members values"><tr><th>Value</th><th>Meaning</th></tr>'
                )
                for v, d in e["values"].items():
                    vs = A.by_qualname[f"{q}::{v}"][0]
                    val = (
                        re.sub(r"//.*", "", source(vs.path)[vs.line - 1])
                        .strip()
                        .rstrip(",")
                    )
                    val = val if "=" in val else v
                    out.append(
                        f'<tr id="{esc(anchor(q + "::" + v))}"><td><code>{esc(val)}</code></td><td>{d}</td></tr>'
                    )
                out.append("</table>")
            if e["members"]:
                out.append(
                    '<table class="members"><tr><th>Member</th><th>What it does</th></tr>'
                )
                for m in e["members"]:
                    names = m[0] if isinstance(m[0], list) else [m[0]]
                    msyms = [
                        s for n in names for s in A.by_qualname[f"{q}::{n}"]]
                    sig = "\n".join(dict.fromkeys(declaration(s)
                                    for s in msyms))
                    mlinks = " ".join(
                        src_link(s.path, s.line, label=f"L{s.line}") for s in msyms[:4]
                    )
                    msearch = " ".join(
                        names + [re.sub("<[^>]+>", "", m[1])]).lower()
                    ids = " ".join(
                        f'data-alias="{esc(anchor(q + "::" + n))}"' for n in names[1:]
                    )
                    out.append(
                        f'<tr id="{esc(anchor(q + "::" + names[0]))}" {ids} data-search="{esc(msearch)}">'
                        f'<td class="m-sig"><pre class="code sig">{esc(sig)}</pre></td>'
                        f'<td class="m-desc">{m[1]} <span class="m-src">{mlinks}</span></td></tr>'
                    )
                out.append("</table>")
            if uses:
                out.append(
                    '<div class="used-in">Used in: '
                    + ", ".join(
                        f'<a href="#uc-{u["id"]}">{esc(u["title"])}</a>' for u in uses
                    )
                    + "</div>"
                )
            out.append("</article>")
        out.append("</div>")

    out.append(
        '<div class="api-unit" id="api-unit-internal"><h3>Internal headers</h3>'
        "<p>These headers implement the API above; applications do not include them, and their "
        'classes may change without notice.</p><table class="compact"><tr><th>Header</th><th>Contents</th></tr>'
    )
    for rel, what in api.INTERNAL_HEADERS:
        out.append(
            f"<tr><td>{src_link('include/zc/' + rel, label=rel)}</td><td>{esc(what)}</td></tr>"
        )
    out.append("</table></div></section>")
    return "\n".join(out)


# ------------------------------------------------------------------ use cases


def resolve_code(ref, uc, A):
    """'mvp:name' (a snippet of this use case), 'lib:name', 'api:qualname', 'test:name'."""
    kind, _, name = ref.partition(":")
    if kind == "mvp":
        sid = f"uc:{uc['id']}:{name}"
        if sid not in SNIPPETS:
            raise GenError(f"use case {uc['id']}: unknown snippet {name}")
        return sid
    if kind == "lib":
        sid = "lib:" + name
        if sid not in SNIPPETS:
            raise GenError(
                f"use case {uc['id']}: unknown library snippet {name}")
        return sid
    if kind == "api":
        return A.decl_snip(name)
    if kind == "test":
        return test_snip(name)
    if kind == "doc":
        if ref not in SNIPPETS:
            raise GenError(
                f"use case {uc['id']}: unknown documentation snippet {ref}")
        return ref
    raise GenError(f"use case {uc['id']}: bad code reference {ref!r}")


def check_diagram(uc, A):
    blocks, seq = uc["blocks"], uc["seq"]
    ids = {b["id"] for b in blocks["blocks"]} | {
        g["id"] for g in blocks.get("groups", [])
    }
    arrows = {a["id"] for a in blocks.get("arrows", [])}
    parts = {p["id"] for p in seq["parts"]}
    for a in blocks.get("arrows", []):
        for end in (a["from"], a["to"]):
            if end not in ids:
                raise GenError(
                    f"use case {uc['id']}: arrow {a['id']} to unknown block {end}"
                )
    for item in blocks["blocks"] + blocks.get("arrows", []) + blocks.get("groups", []):
        item["code"] = [resolve_code(r, uc, A) for r in item.get("code", [])]
        item["d"] = A.expand(item.get("d", ""))
    for k, st in enumerate(seq["steps"]):
        st["d"] = A.expand(st.get("d", ""))
        for end in [st.get("from"), st.get("to")] + st.get("over", []):
            if end is not None and end not in parts:
                raise GenError(
                    f"use case {uc['id']}: step {k + 1} names unknown participant {end}"
                )
        for b in st.get("hl", []):
            if b not in ids and b not in arrows:
                raise GenError(
                    f"use case {uc['id']}: step {k + 1} highlights unknown element {b}"
                )
        st["code"] = [resolve_code(r, uc, A) for r in st.get("code", [])]


def uc_text(uc, text):
    """A use case's text, where {{CODE:mvp:name}} shows a snippet of its own in place, and {{CODE:lib:...}} or
    {{CODE:doc:...}} one of the library or of the documentation."""

    def one(m):
        kind, _, name = m.group(1).partition(":")
        sid = f"uc:{uc['id']}:{name}" if kind == "mvp" else m.group(1)
        if sid not in SNIPPETS:
            raise GenError(f"use case {uc['id']}: its text shows the unknown snippet {m.group(1)}")
        return f'<div class="codeblock" data-snip="{esc(sid)}"></div>'

    return re.sub(r"\{\{CODE:([^}]+)\}\}", one, text)


def plain(html_text):
    """The text of an HTML fragment, without its tags: for places that show text only."""
    return html.unescape(re.sub(r"<[^>]+>", "", html_text))


def render_usecases(A):
    out = ['<section id="usecases"><h2>Use cases</h2>', usecases.INTRO]
    groups = []
    for uc in usecases.USECASES:
        if uc["group"] not in groups:
            groups.append(uc["group"])
    out.append('<div class="uc-index">')
    for g in groups:
        out.append(
            f'<div class="uc-group"><h4>{esc(g)}</h4><ul>'
            + "".join(
                f'<li><a href="#uc-{u["id"]}">{esc(u["title"])}</a> <span class="mute">{esc(plain(u["lead"]))}</span></li>'
                for u in usecases.USECASES
                if u["group"] == g
            )
            + "</ul></div>"
        )
    out.append("</div>")

    diagrams = {}
    for n, uc in enumerate(usecases.USECASES, 1):
        mvp = uc["mvp"]
        snip(f"mvp:{uc['id']}", mvp, whole=True, title=mvp)
        for name, spec in uc.get("snippets", {}).items():
            spec = dict(spec)
            path = spec.pop("path", mvp)
            snip(
                f"uc:{uc['id']}:{name}",
                path,
                spec.pop("start"),
                spec.pop("end", None),
                title=spec.pop("title", path.split("/")[-1]),
                **spec,
            )
        check_diagram(uc, A)
        diagrams[uc["id"]] = {"blocks": uc["blocks"], "seq": uc["seq"]}

        # A program built for several deployments has a target for each; ctest -R runs them all.
        targets = uc.get("targets", ["mvp_" + pathlib.Path(mvp).stem])
        target = uc.get("ctest", targets[0])
        built = " and ".join(f"<code>{t}</code>" for t in targets)
        out.append(f'<article class="usecase" id="uc-{uc["id"]}">')
        out.append(f'<h3><span class="num">{n}</span> {esc(uc["title"])}</h3>')
        out.append(f'<p class="lead">{uc["lead"]}</p>')
        out.append(
            f'<div class="uc-cols"><div><h5>When</h5>{uc["when"]}</div>'
            f'<div><h5>Guarantees</h5><ul class="tight">'
            + "".join(f"<li>{g}</li>" for g in uc["guarantees"])
            + "</ul></div></div>"
        )
        out.append(f'<div class="uc-body">{uc_text(uc, uc["body"])}</div>')
        out.append(
            f'<div class="diagram-pair" data-uc="{uc["id"]}">'
            f'<figure class="diagram block"><figcaption>Block diagram <span class="hint">click a block or an arrow</span></figcaption><div class="svg-host"></div></figure>'
            f'<figure class="diagram seq"><figcaption>Sequence <span class="hint">click a step, or use ◀ ▶</span>'
            f'<span class="seq-ctl"><button class="prev" title="previous step">◀</button><span class="pos"></span>'
            f'<button class="next" title="next step">▶</button><button class="play" title="play">▷</button></span>'
            f'</figcaption><div class="svg-host"></div></figure>'
            f'<aside class="details"><p class="mute">Select an element of either diagram: its explanation and '
            f"the code behind it appear here.</p></aside></div>"
        )
        out.append(
            f'<details class="mvp" open><summary>MVP: <code>{esc(mvp)}</code> '
            f'<span class="mute">build target{"s" if len(targets) > 1 else ""} {built}, run by <code>ctest -R {target}</code></span></summary>'
            f'<div class="codeblock" data-snip="mvp:{uc["id"]}"></div></details>'
        )
        out.append(
            '<div class="uc-cols"><div><h5>API used</h5><p class="chips">'
            + " ".join(A.link(q) for q in uc["api"])
            + "</p></div>"
            '<div><h5>Proven by</h5><ul class="tight tests">'
            + f"<li>{built}: the program above checks its own outcome</li>"
            + "".join(proof_item(t) for t in uc["tests"])
            + "</ul></div></div>"
        )
        if uc.get("pitfalls"):
            out.append(
                '<h5>Pitfalls</h5><ul class="tight">'
                + "".join(f"<li>{p}</li>" for p in uc["pitfalls"])
                + "</ul>"
            )
        out.append("</article>")
    out.append("</section>")
    return "\n".join(out), diagrams


# ------------------------------------------------------------------ comparison


def median(xs):
    return statistics.median(xs)


def render_measured():
    d = json.loads((HERE / "data" / "pingpong_iceoryx2.json").read_text())
    runs = d["runs"]
    sizes = sorted(runs["zec_direct"], key=int)
    rows = [
        ("zec_direct", "zec_direct", True),
        ("iceoryx2 ipc", "iceoryx2 v0.10.1, <code>ipc::Service</code>", False),
        (
            "iceoryx2 ipc_threadsafe",
            "iceoryx2 v0.10.1, <code>ipc_threadsafe::Service</code>",
            False,
        ),
        (
            "hardware floor",
            "hardware floor: one cache line between the two cores",
            False,
        ),
    ]
    top = max(median(runs[k][s]) for k, *_ in rows for s in sizes)
    floor = {s: median(runs["hardware floor"][s]) for s in sizes}
    t = [
        '<div class="scrollx"><table class="measured"><tr><th>Mean half round trip</th>'
        + "".join(f'<th class="num">{s} B</th>' for s in sizes)
        + '<th class="num">× floor, 64 B</th><th>64 B</th></tr>'
    ]
    for k, label, hl in rows:
        cells = "".join(
            f'<td class="num" title="runs: {", ".join(str(x) for x in runs[k][s])}">'
            f"{median(runs[k][s]):.0f} ns</td>"
            for s in sizes
        )
        m64 = median(runs[k]["64"])
        cls = (
            "zec"
            if k == "zec_direct"
            else "floor"
            if k == "hardware floor"
            else "other"
        )
        t.append(
            f"<tr{' class=hl' if hl else ''}><td>{label}</td>{cells}"
            f'<td class="num">{m64 / floor["64"]:.1f}×</td>'
            f'<td><span class="bar {cls}" style="width:{max(2, 180 * m64 / top):.0f}px"></span></td></tr>'
        )
    t.append("</table></div>")
    z, i1, i2, f = (
        median(runs[k]["64"])
        for k in (
            "zec_direct",
            "iceoryx2 ipc",
            "iceoryx2 ipc_threadsafe",
            "hardware floor",
        )
    )
    values = {
        "M_ZEC": f"{z:.0f}",
        "M_ICE": f"{i1:.0f}",
        "M_ICE_TS": f"{i2:.0f}",
        "M_FLOOR": f"{f:.0f}",
        "M_X": f"{i1 / z:.1f}",
        "M_X_TS": f"{i2 / z:.1f}",
        "M_DATE": d["date"],
        "M_MACHINE": esc(d["machine"]),
        "M_ITERS": f"{d['iterations']:,}".replace(",", " "),
        "M_REPS": str(d["repetitions"]),
        "M_CMD": esc(d["command"]),
        "M_LOOP": esc(d["loop"]),
        "M_BUILD_ZEC": esc(d["builds"]["zec_direct"]),
        "M_BUILD_ICE": esc(d["builds"]["iceoryx2"]),
        "M_BUILD_FLOOR": esc(d["builds"]["floor"]),
    }
    return "\n".join(t), values


def render_why():
    b = json.loads(
        (DOCS / "src" / "bench_final.json").read_text())["why"]
    gap = b["real"]["ice"] - b["real"]["zc"]
    proto = b["replay"]["ice"] - b["replay"]["zc"]
    return {
        "W_REPS": str(b["reps"]),
        "W_ZC": str(b["real"]["zc"]),
        "W_ICE": str(b["real"]["ice"]),
        "W_GAP": str(gap),
        "W_PROTO": str(proto),
        "W_CODE": str(gap - proto),
        "W_RZC": str(b["replay"]["zc"]),
        "W_RICE": str(b["replay"]["ice"]),
        "W_I_ZC": str(b["single_core"]["zc_instr"]),
        "W_I_ICE": f"{b['single_core']['ice_instr']:,}".replace(",", " "),
        "W_I_X": f"{b['single_core']['ice_instr'] / b['single_core']['zc_instr']:.1f}",
        "W_ALLOC": str(b["single_core"]["ice_alloc_instr"]),
        "W_FLOOR": str(b["real"]["floor"]),
    }


def render_comparison():
    c = comparison
    libs = c.LIBRARIES
    head = "".join(f"<th>{esc(l['name'])}</th>" for l in libs)
    rows = []
    for key, label, note in c.DIMENSIONS:
        cells = []
        for l in libs:
            cell = l["cells"].get(key, "unknown")
            cls = ""
            if isinstance(cell, tuple):
                cls, cell = cell
            cells.append(f'<td class="{cls}">{cell}</td>')
        rows.append(
            f'<tr><th title="{esc(note)}">{esc(label)}</th>{"".join(cells)}</tr>'
        )
    matrix = f'<div class="scrollx"><table class="matrix"><tr><th></th>{head}</tr>{"".join(rows)}</table></div>'

    cards = []
    for l in libs:
        if l.get("self"):
            continue
        sources = "".join(
            f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a></li>'
            for t, u in l["sources"]
        )
        cards.append(
            f'<article class="lib" id="cmp-{l["id"]}"><h4>{esc(l["name"])}</h4>'
            f'<p class="mute">{l["what"]}</p>{l["notes"]}'
            f"<p><b>Choose it when</b> {l['choose']}</p>"
            f'<details><summary>Sources</summary><ul class="tight">{sources}</ul></details></article>'
        )
    return matrix, "\n".join(cards)


# ------------------------------------------------------------------ page


def fill(text, values, where):
    def sub(m):
        key = m.group(1)
        if key.startswith("API:"):
            return m.group(0)  # resolved once the API reference is bound
        if key not in values:
            raise GenError(f"{where}: unknown placeholder {{{{{key}}}}}")
        return values[key]

    return re.sub(r"\{\{([A-Z0-9_:.\-a-z]+)\}\}", sub, text)


def content(name, values):
    text = (HERE / "content" / name).read_text()

    def code(m):
        kind, _, arg = m.group(1).partition(":")
        return f'<div class="codeblock" data-snip="{esc(arg)}"></div>'

    text = re.sub(
        r"\{\{CODE:([^}]+)\}\}",
        lambda m: f'<div class="codeblock" data-snip="{esc(m.group(1))}"></div>',
        text,
    )
    return fill(text, values, name)


def nav(api_units):
    items = [
        ("overview", "Overview"),
        ("quickstart", "Quick start"),
        ("concepts", "Concepts"),
    ]
    out = ["<ul>"]
    for i, t in items:
        out.append(f'<li><a href="#{i}">{t}</a></li>')
    out.append('<li><a href="#usecases">Use cases</a><ul>')
    for n, uc in enumerate(usecases.USECASES, 1):
        out.append(
            f'<li><a href="#uc-{uc["id"]}"><span class="num">{n}</span>{esc(uc["title"])}</a></li>'
        )
    out.append("</ul></li>")
    out.append('<li><a href="#api">API reference</a><ul>')
    for u, t, *_ in api_units:
        out.append(f'<li><a href="#api-unit-{u}">{esc(t)}</a></li>')
    out.append("</ul></li>")
    for i, t in [
        ("idl", "IDL: zidl"),
        ("comparison", "Comparison"),
        ("build", "Build, test, tools"),
        ("limits", "Limits"),
        ("files", "Files"),
    ]:
        out.append(f'<li><a href="#{i}">{t}</a></li>')
    out.append("</ul>")
    return "\n".join(out)


def files_table():
    rows = []
    for title, entries in usecases.FILES:
        rows.append(f'<tr><th colspan="3">{esc(title)}</th></tr>')
        for path, what in entries:
            local = path.startswith("docs/")
            if local:  # a file of this documentation repository, not of zec_direct
                lines = (DOCS / path[5:]).read_text().split("\n")
                cell = f"<code>{esc(path[5:])}</code>"
            else:
                lines = source(path)
                cell = src_link(path, label=path)
            n = len(lines) - (1 if lines[-1] == "" else 0)
            rows.append(
                f'<tr><td>{cell}</td><td class="num">{n}</td><td>{what}</td></tr>'
            )
    return (
        '<table class="files"><tr><th>File</th><th class="num">lines</th><th>Contents</th></tr>'
        + "".join(rows)
        + "</table>"
    )


def build():
    A = Api()
    for sid, spec in usecases.LIB_SNIPPETS.items():
        spec = dict(spec)
        snip(
            "lib:" + sid,
            spec.pop("path"),
            spec.pop("start", None),
            spec.pop("end", None),
            **spec,
        )
    for sid, spec in usecases.DOC_SNIPPETS.items():
        spec = dict(spec)
        snip(
            sid,
            spec.pop("path"),
            spec.pop("start", None),
            spec.pop("end", None),
            **spec,
        )

    entries = {
        e["sym"] + ("#" + e["match"] if e["match"] else "")
        for u in api.UNITS
        for e in u[4]
    }

    def owner(q):
        """The API entry that documents q: q itself, or the class q is a member of."""
        while q not in entries and "::" in q.partition("#")[0]:
            q = q.partition("#")[0].rsplit("::", 1)[0]
        return q if q in entries else None

    used_in = {}
    for uc in usecases.USECASES:
        for q in uc["api"]:
            q = owner(q.replace("zd::", api.D).replace("zp::", api.P))
            if q and uc not in used_in.setdefault(q, []):
                used_in[q].append(uc)

    uc_html, diagrams = render_usecases(A)
    for d in usecases.EXTRA_DIAGRAMS.values():
        fake = {"id": "extra", "blocks": d, "seq": {"parts": [], "steps": []}}
        check_diagram(fake, A)
    diagrams.update({k: {"blocks": v}
                    for k, v in usecases.EXTRA_DIAGRAMS.items()})

    measured, mvalues = render_measured()
    matrix, cards = render_comparison()
    values = {
        **mvalues,
        **render_why(),
        "MEASURED": measured,
        "MATRIX": matrix,
        "LIBRARY_CARDS": cards,
        "CMP_DATE": comparison.AS_OF,
        "API_COUNT": str(len(A.symbols)),
        "MVP_COUNT": str(len(usecases.USECASES)),
        "TEST_COUNT": str(len(tests())),
        "FILES": files_table(),
    }

    sections = []
    for name in ("overview.html", "concepts.html"):
        sections.append(content(name, values))
    sections.append(uc_html)
    sections.append(render_api(A, used_in))
    for name in (
        "idl.html",
        "comparison.html",
        "build.html",
        "limits.html",
        "files.html",
    ):
        sections.append(content(name, values))
    body = A.expand("\n".join(sections))
    # A link to a use case names one that exists, and a number it shows is its number: the order decides it.
    numbers = {uc["id"]: n for n, uc in enumerate(usecases.USECASES, 1)}
    for uid, shown in re.findall(r'href="#uc-(\w+)">(\d*)', body):
        if uid not in numbers:
            raise GenError(f"a link to the unknown use case {uid}")
        if shown and int(shown) != numbers[uid]:
            raise GenError(f"a link shows use case {uid} as {shown}; it is {numbers[uid]}")
    if "{{" in body:
        raise GenError(
            "unfilled placeholder: " +
            body[body.index("{{"): body.index("{{") + 60]
        )

    used = set(re.findall(r'data-snip="([^"]+)"', body))
    for d in diagrams.values():
        for item in (
            d["blocks"]["blocks"]
            + d["blocks"].get("arrows", [])
            + d["blocks"].get("groups", [])
        ):
            used.update(item.get("code", []))
        for st in d.get("seq", {}).get("steps", []):
            used.update(st.get("code", []))
    missing = used - SNIPPETS.keys()
    if missing:
        raise GenError(f"references to unknown snippets: {sorted(missing)}")

    data = {
        "snippets": {k: SNIPPETS[k] for k in sorted(used)},
        "diagrams": diagrams,
        "source": {"repository": REPO, "ref": REF},
    }
    page = (HERE / "page.html").read_text()
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "</", "<\\/"
    )
    return fill(
        page,
        {
            "CSS": (HERE / "guide.css").read_text(),
            "JS": (HERE / "guide.js").read_text(),
            "NAV": nav(api.UNITS),
            "BODY": body,
            "DATA": data_json,
            "REPO_NOTE": esc(
                REPO or 'local checkout (set "repository" in guide/site.json)'
            ),
            "REF": esc(REF),
        },
        "page.html",
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--check",
        action="store_true",
        help="do not write; exit 1 when index.html is stale",
    )
    ap.add_argument("--source", help="the zec_direct checkout (default: see site.json, ../zec_direct)")
    args = ap.parse_args(argv)
    global ROOT
    ROOT = resolve_root(args.source)
    if not ROOT.is_dir():
        print(f"gen.py: zec_direct checkout not found at {ROOT}; use --source", file=sys.stderr)
        return 2
    try:
        page = build()
    except GenError as e:
        print(f"gen.py: {e}", file=sys.stderr)
        return 2
    if args.check:
        if not OUT.exists() or OUT.read_text() != page:
            print(
                "index.html is not current: run python3 guide/gen.py",
                file=sys.stderr,
            )
            return 1
        return 0
    OUT.write_text(page)
    print(
        f"wrote {OUT} ({len(page.encode()):,} bytes, {len(SNIPPETS)} snippets)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
