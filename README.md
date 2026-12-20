# zec_docs

The documentation of [zec_direct](https://github.com/obradovicn/zc), a header-only C++17 library for zero-copy
publish/subscribe between threads and processes of one Linux host, free from interference.

Published at <https://obradovicn.github.io/zec_docs/>.

| Path | Contents |
|---|---|
| `index.html` | the main documentation: use cases with block and sequence diagrams, API reference, comparison |
| `zc_direct.html` | the design internals: shared objects, protocols, bookkeeping, hazards, performance |
| `kb/` | the knowledge base: the project's decisions and findings in short notes; start at [`kb/README.md`](kb/README.md) |
| `guide/` | the generator of `index.html` and its texts; `guide/site.json` |
| `src/` | the generator of `zc_direct.html`, its texts and the measured numbers (`bench_final.json`) |

## Regenerating the pages

Both pages are generated from a checkout of zec_direct; do not edit them by hand. Every code snippet is cut from the
sources at build time, and the generators fail when the documentation and the code disagree.

Check out both repositories side by side:

```text
zec_direct/   the library
zec_docs/     this repository
```

Then, in `zec_docs`, with Python 3 (standard library only):

```sh
python3 src/gen.py              # writes zc_direct.html
python3 guide/gen.py            # writes index.html; it counts the lines of zc_direct.html, so run it second
python3 src/gen.py --check      # exit 1 when zc_direct.html is stale
python3 guide/gen.py --check    # exit 1 when index.html is stale
```

`guide/site.json` serves both generators:

- `source`: the zec_direct checkout, relative to `site.json`. `--source <path>` or the environment variable
  `ZEC_DIRECT_ROOT` override it.
- `repository` and `ref`: where source links point. With an empty `repository`, they point into the local checkout.
