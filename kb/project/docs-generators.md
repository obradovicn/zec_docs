---
id: project-docs-generators
type: permanent
tags: [project, documentation, tooling, decision]
---
# Documentation generators

> **In one line:** the three HTML pages are generated in zec_docs by Python scripts that cut snippets by pattern and
> fail when the documentation and its sources disagree; `--check` fails while a page is stale. Two pages are cut from
> a zec_direct checkout, the IDL draft from an example and a prototype's output in zec_docs itself.

## Where the sources come from
- [`guide/site.json`](../../guide/site.json) serves the generators: `source` is the zec_direct checkout, relative
  to `site.json` (`../../zec_direct`: the two repositories side by side); `repository` and `ref` are where source
  links into zec_direct point; `docs_repository` and `docs_ref` are where the IDL draft links its own files.
- `--source <path>` or the environment variable `ZEC_DIRECT_ROOT` override `source`; without any of them the
  generators look for `zec_direct` next to zec_docs.
- With an empty `repository` or `docs_repository`, links point into the local checkout.

## `index.html` ← `guide/gen.py`
- **Inputs:**
  - `api.py`: the API reference, bound to every public declaration that `cxxscan.py` finds in the headers;
  - `usecases.py` with `uc_delivery.py`, `uc_typed.py` and `uc_isolation.py`: 14 use cases with text, block and
    sequence diagrams, snippets and tests;
  - `diagrams.py`, `comparison.py`, `content/*.html`, `page.html`, `guide.css`, `guide.js`, `site.json`, and
    `data/pingpong_iceoryx2.json`.
- **It fails on:**
  - an undocumented public declaration, or documentation of something not declared;
  - a snippet whose pattern no longer matches;
  - a link to an unknown symbol, or one to an overloaded free function without `#match`.
- **Code references in diagrams:** `mvp:`, `lib:`, `api:`, `test:`, `doc:`. Text links: an `API:` placeholder in
  double braces, `API:qualified::name` or `API:qualified::name|label`.
- In `usecases.FILES`, a path that starts with `docs/` is a file of zec_docs; every other path is one of zec_direct.

## `zc_direct.html` ← `src/gen.py`
- **Inputs:** `content1.html` to `content3.html`, `content_book.html`, `models.js` (diagram models), `render.js`,
  `style.css`, and `bench_final.json` (the measured numbers).
- **It fails on:** unfilled placeholders, unknown snippets, hazard badges that do not match the hazard table, and a
  link into zec_direct (an `HREF:path` placeholder in double braces) to a path that does not exist.

## `idl.html` ← `idl/gen.py`
- **Inputs:** `content.html` (the text), `diagram.py` (the two-application diagram and its steps), `page.html`, the
  guide's `guide.css`, `guide.js` and `diagrams.py`; snippets of the example (`idl/example/`, Lua), of the sketches
  (`idl/sketch/`), and of what the prototype wrote to `idl/out/`: the IR, reports, generated headers and
  `values.json`, the numbers the text quotes.
- `idl/prototype/run.sh` writes `idl/out/`. It needs Lua 5.4 (`$LUA`, `lua5.4` on the PATH, or a copy it builds from
  lua.org into `idl/prototype/.lua/`, checksum pinned) and records a hash of the example and the prototype.
- **It fails on:** an `idl/out/` older than its inputs, an unknown snippet, value or placeholder, a snippet defined
  but not used, and a diagram element or step that names something unknown.

## Rules
- In zec_docs, run `python3 src/gen.py` and `python3 idl/gen.py` first, then `python3 guide/gen.py`: the main page
  lists the line counts of the other two. Each generator's `--check` compares instead of writing.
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
