---
id: project-docs-generators
type: permanent
tags: [project, documentation, tooling, decision]
---
# Documentation generators

> **In one line:** both HTML pages are generated in zec_docs from a zec_direct checkout, by Python scripts that cut
> snippets by pattern and fail when the documentation and the code disagree; `--check` fails while a page is stale.

## Where the sources come from
- [`guide/site.json`](../../guide/site.json) serves both generators: `source` is the zec_direct checkout, relative
  to `site.json` (`../../zec_direct`: the two repositories side by side); `repository` and `ref` are where source
  links point.
- `--source <path>` or the environment variable `ZEC_DIRECT_ROOT` override `source`; without any of them the
  generators look for `zec_direct` next to zec_docs.
- With an empty `repository`, links point into the local checkout.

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

## Rules
- In zec_docs, run `python3 src/gen.py` first, then `python3 guide/gen.py`: the main page lists the design page's
  line count. `python3 src/gen.py --check` and `python3 guide/gen.py --check` compare instead of writing.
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
