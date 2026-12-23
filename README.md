# zec_docs

The documentation of [zec_direct](https://github.com/obradovicn/zc), a header-only C++17 library for zero-copy
publish/subscribe between threads and processes of one Linux host, free from interference.

Published at <https://obradovicn.github.io/zec_docs/>.

| Path | Contents |
|---|---|
| `index.html` | the main documentation: use cases with block and sequence diagrams, API reference, comparison |
| `zc_direct.html` | the design internals: shared objects, protocols, bookkeeping, hazards, performance |
| `idl.html` | the IDL from model to deployment: zidl and `zc::idl`, with an interactive walkthrough of two applications |
| `kb/` | the knowledge base: the project's decisions and findings in short notes; start at [`kb/README.md`](kb/README.md) |
| `guide/` | the generator of `index.html` and its texts; `guide/site.json` |
| `src/` | the generator of `zc_direct.html`, its texts and the measured numbers (`bench_final.json`) |
| `idl/` | the generator of `idl.html`, its text and diagram, `run.sh` with the catalogues of mistakes and of changes, and what zidl wrote (`idl/out/`) |

## Regenerating the pages

The pages are generated; do not edit them by hand. All three are cut from a checkout of zec_direct: every code snippet comes from the sources at build time, and the generators fail when the documentation and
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
- `docs_repository` and `docs_ref`: where `idl.html` links the files of this repository (what zidl wrote, in
  `idl/out/`). With an empty `docs_repository`, they point to the files next to the page.

### The IDL page

`idl.html` describes zec_direct's IDL example (`examples/idl`: Lua files and two programs), and quotes what zec_direct's
zidl (`tools/zidl`) makes of it: its findings, the generated headers, and the reports, all in `idl/out/`. After a change
to the example or to zidl, run `idl/run.sh` before the page's generator, which refuses an `idl/out/` older than its
inputs:

```sh
idl/run.sh                      # needs Lua 5.4: $LUA, lua5.4 on the PATH, or it builds one into idl/.lua/
python3 idl/gen.py
```
