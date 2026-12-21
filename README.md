# zec_docs

The documentation of [zec_direct](https://github.com/obradovicn/zc), a header-only C++17 library for zero-copy
publish/subscribe between threads and processes of one Linux host, free from interference.

Published at <https://obradovicn.github.io/zec_docs/>.

| Path | Contents |
|---|---|
| `index.html` | the main documentation: use cases with block and sequence diagrams, API reference, comparison |
| `zc_direct.html` | the design internals: shared objects, protocols, bookkeeping, hazards, performance |
| `idl.html` | a design draft: the IDL chain from model to deployment, with an interactive walkthrough of two applications |
| `kb/` | the knowledge base: the project's decisions and findings in short notes; start at [`kb/README.md`](kb/README.md) |
| `guide/` | the generator of `index.html` and its texts; `guide/site.json` |
| `src/` | the generator of `zc_direct.html`, its texts and the measured numbers (`bench_final.json`) |
| `idl/` | the generator of `idl.html`, its text and diagram, the example it describes (`idl/example/`), and the prototype that computes its numbers (`idl/prototype/`) |

## Regenerating the pages

The pages are generated; do not edit them by hand. `index.html` and `zc_direct.html` are cut from a checkout of
zec_direct: every code snippet comes from the sources at build time, and the generators fail when the documentation and
the code disagree.

Check out both repositories side by side:

```text
zec_direct/   the library
zec_docs/     this repository
```

Then, in `zec_docs`, with Python 3 (standard library only):

```sh
python3 src/gen.py              # writes zc_direct.html
python3 idl/gen.py              # writes idl.html
python3 guide/gen.py            # writes index.html; it counts the lines of the other two, so run it last
python3 src/gen.py --check      # exit 1 when zc_direct.html is stale
python3 idl/gen.py --check      # exit 1 when idl.html is stale
python3 guide/gen.py --check    # exit 1 when index.html is stale
```

`guide/site.json` serves the generators:

- `source`: the zec_direct checkout, relative to `site.json`. `--source <path>` or the environment variable
  `ZEC_DIRECT_ROOT` override it.
- `repository` and `ref`: where source links into zec_direct point. With an empty `repository`, they point into the
  local checkout.
- `docs_repository` and `docs_ref`: where `idl.html` links its own files. With an empty `docs_repository`, they point
  to the files next to the page.

### The IDL draft

`idl.html` describes an example (`idl/example/`, Lua files), and quotes what a prototype computed from it: the IR, the
checker's findings, generated headers and reports, all in `idl/out/`. After changing the example or the prototype,
run the prototype before the page's generator, which refuses an `idl/out/` older than its inputs:

```sh
idl/prototype/run.sh            # needs Lua 5.4: $LUA, lua5.4 on the PATH, or it builds one into idl/prototype/.lua/
python3 idl/gen.py
```
