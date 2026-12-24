---
id: project-docs-generators
type: permanent
tags: [project, documentation, tooling, decision]
---
# Documentation generators

> **In one line:** the three HTML pages are generated in zec_docs by Python scripts that cut snippets by pattern and
> fail when the documentation and its sources disagree; `--check` fails while a page is stale. All three are cut from
> a zec_direct checkout; the IDL page also quotes the output of zec_direct's zidl, which `idl/run.sh` runs with
> Lua 5.4.

## Where the sources come from
- [`guide/site.json`](../../guide/site.json) serves the generators: `source` is the zec_direct checkout, relative
  to `site.json` (`../../zec_direct`: the two repositories side by side); `repository` and `ref` are where source
  links into zec_direct point; `docs_repository` and `docs_ref` are where links to zec_docs's own files point.
- `--source <path>` or the environment variable `ZEC_DIRECT_ROOT` override `source`; without any of them the
  generators look for `zec_direct` next to zec_docs.
- With an empty `repository` or `docs_repository`, links point into the local checkout.

## `index.html` ← `guide/gen.py`
- **Inputs:**
  - `api.py`: the API reference, bound to every public declaration that `cxxscan.py` finds in the headers;
  - `usecases.py` with `uc_delivery.py`, `uc_isolation.py` and `uc_idl.py`: 19 use cases, the library's first and
    then the IDL layer's, with text, block and sequence diagrams, snippets and tests;
  - `diagrams.py`, `comparison.py`, `content/*.html`, `page.html`, `guide.css`, `guide.js`, `site.json`, and
    `data/pingpong_iceoryx2.json`.
- **It fails on:**
  - an undocumented public declaration, or documentation of something not declared;
  - a snippet whose pattern no longer matches;
  - a link to an unknown symbol, or one to an overloaded free function without `#match`;
  - a link to a use case that does not exist, or that shows another use case's number.
- **Code references in diagrams:** `mvp:`, `lib:`, `api:`, `test:`, `doc:`. Text links: an `API:` placeholder in
  double braces, `API:qualified::name` or `API:qualified::name|label`. A use case's text can show a snippet in place:
  a `CODE:mvp:name` placeholder in double braces, or `CODE:lib:...` and `CODE:doc:...`.
- In `usecases.FILES`, a path that starts with `docs/` is a file of zec_docs; every other path is one of zec_direct.

## `zc_direct.html` ← `src/gen.py`
- **Inputs:** `content1.html` to `content3.html`, `content_book.html`, `models.js` (diagram models), `render.js`,
  `style.css`, and `bench_final.json` (the measured numbers).
- **It fails on:** unfilled placeholders, unknown snippets, hazard badges that do not match the hazard table, a test
  name that is not a `ZT_TEST` in zec_direct's `tests/`, and a link into zec_direct (an `HREF:path` placeholder in
  double braces) to a path that does not exist.

## `idl.html` ← `idl/gen.py`
- **zidl first:** `idl/run.sh` runs zec_direct's `tools/zidl/zidl.lua` on zec_direct's `examples/idl`, the spec tree
  the page describes. It writes what the page quotes to `idl/out/`: zidl's reports, the generated headers, the
  numbers the text quotes, and the outputs of the catalogues of mistakes and of changes (`idl/mistakes.sh`,
  `idl/changes.sh`).
- `idl/run.sh` needs Lua 5.4: `$LUA`, `lua5.4` on the PATH, or a copy that it builds from lua.org into `idl/.lua/`,
  checksum pinned.
- **Inputs of `idl/gen.py`:** in zec_docs, `content.html` (the text), `diagram.py` (the two-application diagram and
  its steps), `page.html`, the guide's `guide.css`, `guide.js` and `diagrams.py`, and `idl/out/`; in zec_direct, the
  spec tree, the example programs `examples/idl/apps/*/*.cpp`, and zidl. `python3 idl/gen.py --root` prints the
  zec_direct checkout it uses.
- zidl lives only in zec_direct: zec_docs has no copy of it, and no example of its own.
- **It fails on:** an `idl/out/` older than the example, zidl or the scripts that ran it; a snippet whose pattern no
  longer matches; an unknown snippet, value or placeholder; a snippet defined but not used; a diagram element or
  step that names something unknown; and a how-to that does not name exactly the encodings and layouts of zidl
  (`tools/zidl/dsl.lua`), each marked by an `ENC:` placeholder in double braces.

## Rules
- In zec_docs, run `python3 src/gen.py` and `python3 idl/gen.py` first, then `python3 guide/gen.py`: the main page
  lists the line counts of the other two. Each generator's `--check` compares instead of writing.
- After a change to zidl or to `examples/idl` in zec_direct, run `idl/run.sh`, then `python3 idl/gen.py`.
- Keep every f-string of the generators on one line: replacement fields that span lines need Python 3.12.
- The documentation describes the current design only, with no version history.
- **Checking in a browser:**
  - use headless Chrome with a fresh `--user-data-dir` each run;
  - inject a script that collects errors and use `--dump-dom`;
  - for screenshots, hide the other sections with injected CSS rather than scrolling to an anchor.

## Links
- child_of → [Working on the project](README.md)
- related → [Use cases](use-cases.md)
- related → [Conventions](conventions.md)
- related → [zidl](../typed/zidl.md)
